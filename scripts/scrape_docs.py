import requests
from bs4 import BeautifulSoup
import json
import os
import re
import sys
import time
import argparse

# Base URL for TouchDesigner documentation
BASE_URL = "https://docs.derivative.ca"
CATEGORY_URL = "https://docs.derivative.ca/Category:Python_Reference"
CATEGORY_URL2 = "https://docs.derivative.ca/index.php?title=Category:Python_Reference&pagefrom=InSOP+Class"
CATEGORY_URL3 = "https://docs.derivative.ca/index.php?title=Category:Python_Reference&pagefrom=RevolveSOP+Class"
CATEGORY_URL = CATEGORY_URL3
def get_soup(url):
    """Fetches the URL and returns a BeautifulSoup object."""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return BeautifulSoup(response.content, 'html.parser')
    except requests.RequestException as e:
        print(f"Warning: Could not fetch {url}. Error: {e}")
        return None

def clean_text(text):
    """Cleans up whitespace and newlines."""
    if not text:
        return ""
    return re.sub(r'\s+', ' ', text).strip()

def split_camel_case(name):
    """
    Splits CamelCase into Snake_Case for URL generation.
    e.g. AudioBandEQ -> Audio_Band_EQ
    """
    # Insert underscore between lower+upper (e.g. bandEQ -> band_EQ)
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    # Insert underscore between lower+Upper (e.g. dE -> d_E)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)

def get_soup_with_retries(urls):
    """Try fetching soup from a list of potential URLs."""
    for url in urls:
        print(f"  Trying URL: {url} ... ", end="", flush=True)
        soup = get_soup(url)
        if soup:
            # Check if it's a valid page or empty/redirect
            # MediaWiki 404s usually return a page saying "There is currently no text in this page."
            if "There is currently no text in this page" in soup.get_text():
                print("Page exists but empty.")
                continue
            
            print("Found!")
            return soup
        print("Not Found.")
    return None

def parse_class_page(class_name):
    """Parses the Python Class page (e.g., NoisePOP_Class)."""
    
    # Generate potential URLs
    potential_names = [
        f"{class_name}_Class",
        f"{class_name.lower()}_Class", # Try fully lowercased class name
    ]
    
    families = ["POP", "CHOP", "SOP", "DAT", "MAT", "TOP", "COMP"]
    for fam in families:
        if class_name.endswith(fam):
            base = class_name[:-len(fam)]
            potential_names.append(f"{base.lower()}{fam}_Class")
            break

    urls = [f"{BASE_URL}/{name}" for name in potential_names]
    # Remove duplicates preserving order
    urls = list(dict.fromkeys(urls))

    soup = get_soup_with_retries(urls)
    
    data = {
        "inherits": "",
        "members": {},
        "methods": {},
        "callbacks": []
    }
    
    if not soup:
        print("  Warning: Could not find Class documentation.")
        return data

    content_div = soup.find('div', {'class': 'mw-parser-output'})
    if not content_div:
        return data

    # Check for nested mw-parser-output
    nested_content = content_div.find('div', {'class': 'mw-parser-output'})
    if nested_content:
        content_div = nested_content

    # 1. Find Inheritance
    count = 0
    for child in content_div.children:
        if not child.name:
            continue
            
        text = child.get_text()
        if "inherits from" in text:
            match = re.search(r"inherits from (?:the\s+)?(\w+)", text)
            if match:
                data["inherits"] = match.group(1)
                break
        count += 1
        if count > 20:
            break

    # 2. Parse Members, Methods, and Callbacks
    current_section = None # 'members', 'methods', 'callbacks'
    target_class_scope = True 

    for child in content_div.children:
        if child.name == 'h1':
            header_text = child.get_text().strip()
            if "Class" in header_text and class_name.lower() not in header_text.lower():
                target_class_scope = False
                break
        
        if not target_class_scope:
            break

        if child.name == 'h2':
            header_text = child.get_text().strip()
            if "Members" in header_text:
                current_section = "members"
            elif "Methods" in header_text:
                current_section = "methods"
            elif "Callbacks" in header_text:
                current_section = "callbacks"
            elif "Class" in header_text:
                 if class_name.lower() not in header_text.lower():
                     target_class_scope = False
                     break
            else:
                current_section = None
            continue

        if current_section and child.name in ['p', 'div', 'dl', 'pre', 'code']:
            # Handle Callbacks (usually in pre or code blocks, or described in text)
            if current_section == "callbacks":
                # Look for code blocks showing definitions
                if child.name in ['pre', 'code'] or (child.name == 'div' and child.find('pre')):
                    code_text = child.get_text()
                    # Find function definitions: def onSomething(args):
                    matches = re.finditer(r"def\s+(\w+)\s*\((.*?)\):", code_text)
                    for m in matches:
                        cb_name = m.group(1)
                        cb_args = m.group(2)
                        data["callbacks"].append({
                            "name": cb_name,
                            "args": cb_args,
                            "desc": "" # Description often precedes or follows, tricky to capture perfectly reliably without complex logic
                        })
                # Sometimes callbacks are listed as members (dt/dd) or text
                continue

            text_content = child.get_text().strip()
            if not text_content:
                continue

            if "No operator specific" in text_content:
                continue

            if current_section == "members":
                # Handle DL/DT/DD
                if child.name == 'dl':
                    for dt in child.find_all('dt'):
                        line = dt.get_text().strip()
                        member_match = re.match(r"^\s*(\w+)\s*→\s*(.*?)\s*:", line)
                        if member_match:
                            m_name = member_match.group(1)
                            m_type = member_match.group(2).strip()
                            
                            desc = ""
                            dd = dt.find_next_sibling('dd')
                            if dd:
                                desc = clean_text(dd.get_text())
                            
                            is_readonly = "(Read Only)" in m_type
                            final_type = m_type.replace("(Read Only)", "").strip()

                            data["members"][m_name] = {
                                "type": final_type,
                                "desc": desc,
                                "readonly": is_readonly
                            }
                    continue

                # Handle plain paragraphs
                lines = text_content.split('\n')
                for line in lines:
                    member_match = re.match(r"^\s*(\w+)\s*→\s*(.*?)\s*:", line)
                    if member_match:
                        m_name = member_match.group(1)
                        m_type = member_match.group(2).strip()
                        
                        desc = ""
                        parts = line.split(':', 1)
                        if len(parts) > 1:
                            desc = clean_text(parts[1])
                        
                        next_node = child.find_next_sibling()
                        if next_node and next_node.name == 'blockquote':
                            desc += " " + clean_text(next_node.get_text())

                        is_readonly = "(Read Only)" in m_type
                        final_type = m_type.replace("(Read Only)", "").strip()

                        data["members"][m_name] = {
                            "type": final_type,
                            "desc": desc,
                            "readonly": is_readonly
                        }

            elif current_section == "methods":
                 lines = text_content.split('\n')
                 for line in lines:
                    if '→' in line and ':' in line:
                         name_match = re.match(r"^\s*(\w+)\(", line)
                         if name_match:
                             m_name = name_match.group(1)
                             
                             sig_end = line.find('→')
                             signature = line[:sig_end].strip() if sig_end != -1 else line.split(':')[0]
                             
                             desc = ""
                             parts = line.split(':', 1)
                             if len(parts) > 1:
                                 desc = clean_text(parts[1])
                             
                             next_node = child.find_next_sibling()
                             if next_node and next_node.name == 'blockquote':
                                 desc += " " + clean_text(next_node.get_text())
                                 
                             data["methods"][m_name] = {
                                 "signature": signature,
                                 "desc": desc
                             }

    return data

def parse_op_page(op_url_name_input):
    """Parses the Operator page (e.g., Noise_POP)."""
    
    candidates = [op_url_name_input]
    
    if "_" not in op_url_name_input:
        split_name = split_camel_case(op_url_name_input)
        candidates.append(split_name)
    else:
        if op_url_name_input.endswith("_CHOP") or op_url_name_input.endswith("_POP") or \
           op_url_name_input.endswith("_SOP") or op_url_name_input.endswith("_DAT") or \
           op_url_name_input.endswith("_TOP") or op_url_name_input.endswith("_MAT") or \
           op_url_name_input.endswith("_COMP"):
               
            parts = op_url_name_input.rsplit('_', 1)
            base = parts[0]
            suffix = parts[1]
            split_base = split_camel_case(base)
            candidates.append(f"{split_base}_{suffix}")

    urls = [f"{BASE_URL}/{name}" for name in candidates]
    urls = list(dict.fromkeys(urls))
    
    soup = get_soup_with_retries(urls)
    
    data = {
        "summary": "",
        "parameters": {}
    }
    
    if not soup:
        print("  Warning: Could not find Operator documentation.")
        return data

    # 1. Summary
    summary_h2 = soup.find('span', id='Summary')
    if summary_h2:
        parent_h2 = summary_h2.parent
        summary_text = ""
        curr = parent_h2.find_next_sibling()
        while curr and curr.name not in ['h2', 'h3']:
            if curr.name == 'p':
                summary_text += curr.get_text() + " "
            curr = curr.find_next_sibling()
        data["summary"] = clean_text(summary_text)

    # 2. Parameters
    for h2 in soup.find_all('h2'):
        header_text = h2.get_text()
        if "Parameters -" in header_text:
            page_name = header_text.replace("Parameters -", "").replace("Page", "").strip()
            data["parameters"][page_name] = []
            
            curr = h2.find_next_sibling()
            while curr and curr.name != 'h2':
                processed = False
                
                # Check for div with class parName (or span inside it)
                if curr.name == 'div':
                    span_par = curr.find('span') # Usually has class parName or parNamePOP
                    code_tag = curr.find('code')
                    
                    if span_par and code_tag:
                         label = span_par.get_text().strip()
                         name = code_tag.get_text().strip()
                         
                         full_text = curr.get_text()
                         if " - " in full_text:
                             desc = full_text.split(" - ", 1)[1].strip()
                         else:
                             desc = full_text.replace(label, "").replace(name, "").strip().lstrip("- ")
                             
                         data["parameters"][page_name].append({
                            "label": label,
                            "name": name,
                            "desc": desc
                        })
                         processed = True

                # Fallback to P tag check
                if not processed and curr.name == 'p':
                    b_tag = curr.find('b')
                    code_tag = curr.find('code')
                    
                    if b_tag and code_tag:
                        label = b_tag.get_text().strip()
                        name = code_tag.get_text().strip()
                        full_text = curr.get_text()
                        if " - " in full_text:
                             desc = full_text.split(" - ", 1)[1].strip()
                        else:
                             desc = full_text.replace(label, "").replace(name, "").strip().lstrip("- ")

                        data["parameters"][page_name].append({
                            "label": label,
                            "name": name,
                            "desc": desc
                        })
                        processed = True
                    elif " - " in curr.get_text():
                         text = curr.get_text()
                         parts = text.split(" - ", 1)
                         if len(parts) > 1:
                            label_name = parts[0].strip()
                            desc = parts[1].strip()
                            tokens = label_name.split()
                            if len(tokens) >= 2:
                                name = tokens[-1]
                                label = " ".join(tokens[:-1])
                                data["parameters"][page_name].append({
                                    "label": label,
                                    "name": name,
                                    "desc": desc
                                })
                                processed = True

                curr = curr.find_next_sibling()

    return data

def scrape_single_class(class_name):
    # Heuristic for Op Name: NoisePOP -> Noise_POP
    families = ["POP", "CHOP", "SOP", "DAT", "MAT", "TOP", "COMP"]
    op_name = class_name
    
    for fam in families:
        if class_name.endswith(fam) and not class_name == fam:
            base = class_name[:-len(fam)]
            op_name = f"{base}_{fam}"
            break
            
    print(f"Processing Class: {class_name}")
    print(f"Inferred Op URL Base: {op_name}")

    # Scrape
    class_data = parse_class_page(class_name)
    op_data = parse_op_page(op_name)

    # Merge
    final_data = {
        "name": class_name,
        "inherits": class_data.get("inherits", ""),
        "summary": op_data.get("summary", ""),
        "members": class_data.get("members", {}),
        "methods": class_data.get("methods", {}),
        "callbacks": class_data.get("callbacks", []),
        "parameters": op_data.get("parameters", {})
    }

    # Save
    output_dir = os.path.join(os.path.dirname(__file__), "..", "references")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{class_name}.json")
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
        
    print(f"Successfully saved to {output_path}")

def get_class_list_from_category():
    """Fetches the category page and returns a list of class names."""
    print(f"Fetching {CATEGORY_URL}...")
    try:
        response = requests.get(CATEGORY_URL, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
    except Exception as e:
        print(f"Error fetching category page: {e}")
        return []

    classes = []
    
    mw_pages = soup.find('div', id='mw-pages')
    if not mw_pages:
        print("Could not find 'mw-pages' div.")
        return []

    for link in mw_pages.find_all('a'):
        title = link.get('title')
        href = link.get('href')
        text = link.get_text()
        
        if not title or "Category:" in title or "Special:" in title:
            continue
            
        if "Class" in text:
            class_name = text.replace(" Class", "").strip()
            classes.append(class_name)
        elif href and href.endswith("_Class"):
            class_name = href.replace("_Class", "").lstrip("/")
            classes.append(class_name)
        else:
            # Add it anyway if it's in the list, might be a class without suffix
            classes.append(text)

    return sorted(list(set(classes)))

def main():
    parser = argparse.ArgumentParser(description="Scrape TouchDesigner API docs.")
    parser.add_argument("class_name", nargs="?", help="Specific class name to scrape (e.g. NoisePOP)")
    parser.add_argument("--category", action="store_true", help="Scrape all classes from Category:Python_Reference")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of classes to scrape when using --category (0 = no limit)")

    args = parser.parse_args()

    if args.category:
        classes = get_class_list_from_category()
        print(f"Found {len(classes)} classes.")
        
        to_process = classes
        if args.limit > 0:
            to_process = classes[:args.limit]
            print(f"Limiting to first {args.limit} classes.")
            
        for i, cls in enumerate(to_process):
            print(f"\n[{i+1}/{len(to_process)}] Processing {cls}...")
            scrape_single_class(cls)
            time.sleep(1) # Polite delay
    elif args.class_name:
        scrape_single_class(args.class_name)
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()
