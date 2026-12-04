import os
import gc
import json
import pickle
import hashlib
import docx
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OllamaEmbeddings
from rank_bm25 import BM25Okapi

# --- CONFIGURATION ---
KNOWLEDGE_DIR = "./Knowledge"
PERSIST_DIRECTORY = "./chroma_db"
IMAGE_DIR = "./assets/images"
MANIFEST_FILE = "./ingestion_manifest.json"
BM25_CACHE_FILE = "./bm25_cache.pkl"
BATCH_SIZE = 50  # Prevents Ollama HTTP timeouts on CPU

os.makedirs(IMAGE_DIR, exist_ok=True)

# 1. Hashing for Delta Ingestion with Lock Protection
def get_file_hash(filepath):
    try:
        hasher = hashlib.sha256()
        with open(filepath, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()
    except PermissionError:
        print(f"⚠️ Warning: Permission denied on {filepath}. File might be locked by another application.")
        return None
    except Exception as e:
        print(f"⚠️ Error hashing {filepath}: {e}")
        return None

def load_manifest():
    if os.path.exists(MANIFEST_FILE):
        with open(MANIFEST_FILE, "r") as f:
            return json.load(f)
    return {}

def save_manifest(manifest):
    with open(MANIFEST_FILE, "w") as f:
        json.dump(manifest, f, indent=4)

# 2. Markdown Table Converter
def table_to_markdown(table):
    markdown = "\n"
    for i, row in enumerate(table.rows):
        row_text = [cell.text.strip().replace("\n", " ") for cell in row.cells]
        markdown += "| " + " | ".join(row_text) + " |\n"
        if i == 0:
            markdown += "| " + " | ".join(["---"] * len(row_text)) + " |\n"
    return markdown + "\n"

# 3. Collision-Safe Image Extractor
def extract_images_from_docx(doc, doc_filename, image_output_dir):
    images_mapping = {}
    image_count = 0
    safe_prefix = os.path.splitext(doc_filename)[0].replace(" ", "_")
    
    for rel_id, rel in doc.part.rels.items():
        if "image" in rel.target_ref:
            try:
                image_count += 1
                ext = os.path.splitext(rel.target_ref)[-1] or ".png"
                image_name = f"{safe_prefix}_img_{image_count}{ext}"
                local_image_path = os.path.join(image_output_dir, image_name)
                
                with open(local_image_path, "wb") as f:
                    f.write(rel.target_part.blob)
                
                images_mapping[rel_id] = local_image_path
            except Exception as e:
                print(f" ⚠️ Skipping corrupted image in {doc_filename}: {e}")
    return images_mapping

# 4. Heading-Aware Document Parser with Lock Protection
def parse_docx_completely(file_path, filename, image_output_dir):
    try:
        doc = docx.Document(file_path)
        images_map = extract_images_from_docx(doc, filename, image_output_dir)
        body_elements = []

        for element in doc.element.body:
            if element.tag.endswith('p'):
                para = docx.text.paragraph.Paragraph(element, doc)
                text = para.text.strip()
                
                style_name = para.style.name.lower() if para.style else ""
                if text:
                    if "heading 1" in style_name or "title" in style_name:
                        text = f"\n\n# {text}\n"
                    elif "heading 2" in style_name:
                        text = f"\n\n## {text}\n"
                    elif "heading 3" in style_name:
                        text = f"\n\n### {text}\n"

                # Inject inline image placeholders
                xml_str = para._p.xml
                for rel_id, img_path in images_map.items():
                    if rel_id in xml_str:
                        text += f"\n\n[LOCAL_IMAGE: {img_path}]\n\n"

                if text:
                    body_elements.append(text)

            elif element.tag.endswith('tbl'):
                table = docx.table.Table(element, doc)
                body_elements.append(table_to_markdown(table))

        return "\n\n".join(body_elements)
    except PermissionError:
        print(f"⚠️ Permission Denied: Could not parse {filename}. Ensure Microsoft Word is closed.")
        return None
    except Exception as e:
        print(f"⚠️ Error parsing document {filename}: {e}")
        return None

# --- INGESTION PIPELINE ---
print("Initializing ChromaDB & Ollama Embeddings...")
embeddings = OllamaEmbeddings(
    model="nomic-embed-text",
    model_kwargs={"keep_alive": "1h"}
)
vector_store = Chroma(persist_directory=PERSIST_DIRECTORY, embedding_function=embeddings)

# --- DB SELF-HEALING SYNC CHECK ---
# If ChromaDB is empty but manifest still has records, clear the manifest to force re-indexing
manifest = load_manifest()
try:
    db_test = vector_store.get()
    if not db_test or not db_test.get("ids"):
        print("🔍 ChromaDB is completely empty! Resetting manifest to force re-ingestion of all runbooks...")
        manifest = {}
except Exception as e:
    print(f"🔍 Manifest status checked: {e}")

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=2200,
    chunk_overlap=400,
    separators=["\n\n# ", "\n\n## ", "\n\n### ", "\n\n", "\n", " "]
)

files_updated = False
current_files_on_disk = set()

for root, dirs, files in os.walk(KNOWLEDGE_DIR):
    for filename in files:
        file_path = os.path.join(root, filename)
        
        # Check if the file is a supported format (.docx, .md, .txt) and not a temporary lock
        is_supported = filename.endswith(".docx") or filename.endswith(".md") or filename.endswith(".txt")
        is_not_temp = not filename.startswith("~$")
        
        if is_supported and is_not_temp:
            current_files_on_disk.add(file_path)
            
            file_hash = get_file_hash(file_path)
            if file_hash is None:
                print(f"-> Skipping locked file: {filename}.")
                continue
            
            # Skip file if it matches our hash manifest
            if manifest.get(file_path) == file_hash:
                print(f"Skipping (Unchanged): {filename}")
                continue
            
            # Delete old vectors if modifying an existing file
            if file_path in manifest:
                print(f"Updating modified file: {filename} (Purging old vectors...)")
                vector_store._collection.delete(where={"source": file_path})
            else:
                print(f"Ingesting new file: {filename}")

            parent_folder = os.path.basename(root)
            team_name = parent_folder if parent_folder != "Knowledge" else "General"

            # Parse according to file format
            if filename.endswith(".docx"):
                parsed_text = parse_docx_completely(file_path, filename, IMAGE_DIR)
            else:
                # Direct, safe read for .md and .txt files
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        parsed_text = f.read()
                except Exception as e:
                    print(f"⚠️ Error reading text file {filename}: {e}")
                    parsed_text = None

            if parsed_text is None:
                continue

            raw_doc = Document(
                page_content=parsed_text,
                metadata={"team": team_name, "filename": filename, "source": file_path}
            )
            
            chunks = text_splitter.split_documents([raw_doc])
            print(f" -> Split into {len(chunks)} chunks. Indexing in batches of {BATCH_SIZE}...")

            # Index chunks in small micro-batches to prevent thread lockups
            for i in range(0, len(chunks), BATCH_SIZE):
                batch = chunks[i : i + BATCH_SIZE]
                vector_store.add_documents(batch)
                print(f"    Indexed batch {i // BATCH_SIZE + 1}/{(len(chunks) - 1) // BATCH_SIZE + 1}")

            manifest[file_path] = file_hash
            save_manifest(manifest)
            files_updated = True

            # Manual clean up to maintain a low RAM profile on standard laptops
            del parsed_text, raw_doc, chunks
            gc.collect()

# Clear out deleted files from database
deleted_files = set(manifest.keys()) - current_files_on_disk
for dead_file in deleted_files:
    print(f"Removing deleted file from DB: {dead_file}")
    vector_store._collection.delete(where={"source": dead_file})
    del manifest[dead_file]
    save_manifest(manifest)
    files_updated = True

# --- REBUILD & CACHE BM25 ---
if files_updated or not os.path.exists(BM25_CACHE_FILE):
    print("\nRebuilding and caching BM25 keyword index...")
    all_docs = vector_store.get()
    doc_texts = all_docs["documents"]
    metas = all_docs["metas"] if "metas" in all_docs else all_docs["metadatas"]
    
    if doc_texts:
        tokenized_corpus = [doc.lower().split() for doc in doc_texts]
        bm25 = BM25Okapi(tokenized_corpus)
        with open(BM25_CACHE_FILE, "wb") as f:
            pickle.dump({"bm25": bm25, "texts": doc_texts, "metas": metas}, f)
        print(f"Cached {len(doc_texts)} total chunks to {BM25_CACHE_FILE}!")
    else:
        print("Database is currently empty.")
else:
    print("\nNo changes detected. Vector DB and keyword caches are completely synchronized.")
