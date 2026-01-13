import json
import os
import sys

# Set paths relative to script location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.join(os.path.dirname(BASE_DIR), 'references')

def load_class_data(class_name):
    """Load JSON data for a single class."""
    possible_names = [class_name]
    if class_name.endswith('_Class'):
        possible_names.append(class_name[:-6])
    
    for name in possible_names:
        file_path = os.path.join(REF_DIR, f"{name}.json")
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading {name}: {e}")
                return None
    return None

def get_full_class_hierarchy(start_class):
    """Recursively get inheritance chain (Child -> Parent -> Grandparent)."""
    hierarchy = []
    current_name = start_class
    
    while current_name:
        data = load_class_data(current_name)
        if not data:
            break
        hierarchy.append(data)
        current_name = data.get('inherits') # Get parent class name
    
    return hierarchy

def list_class_info(class_name):
    hierarchy = get_full_class_hierarchy(class_name)
    if not hierarchy:
        print(f"Class '{class_name}' not found in {REF_DIR}")
        return

    # Store final merged results (Key -> Source Class)
    all_members = {}
    all_methods = {}

    # Traverse from Base to Child to populate maps (Grandparent -> Parent -> Child)
    # This ensures Child overrides Parent
    for cls_data in reversed(hierarchy):
        c_name = cls_data.get('name')
        
        # Merge Members
        for m_name, m_data in cls_data.get('members', {}).items():
            m_data['_source'] = c_name
            all_members[m_name] = m_data
            
        # Merge Methods
        for m_name, m_data in cls_data.get('methods', {}).items():
            m_data['_source'] = c_name
            all_methods[m_name] = m_data

    # Output formatted text
    print(f"=== Class: {class_name} ===")
    summary = hierarchy[0].get('summary', 'No summary available.')
    print(f"Summary: {summary}")
    print(f"Inheritance: {' -> '.join([h['name'] for h in hierarchy])}\n")
    
    print("[Members]")
    if not all_members:
        print("  (None)")
    else:
        for name in sorted(all_members.keys()):
            info = all_members[name]
            source = info.get('_source', 'unknown')
            m_type = info.get('type', 'unknown')
            desc = info.get('desc', '').replace('\n', ' ')
            is_readonly = info.get('readonly', False)
            access_str = " [Read-Only]" if is_readonly else ""
            
            print(f"  - {name} ({m_type}){access_str} (from {source})")
            if desc:
                print(f"    {desc}")

    print("\n[Methods]")
    if not all_methods:
        print("  (None)")
    else:
        for name in sorted(all_methods.keys()):
            info = all_methods[name]
            source = info.get('_source', 'unknown')
            desc = info.get('desc', '').replace('\n', ' ')
            signature = info.get('signature', name)
            
            print(f"  - {signature} (from {source})")
            if desc:
                print(f"    {desc}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python list_class.py <ClassName>")
    else:
        list_class_info(sys.argv[1])
