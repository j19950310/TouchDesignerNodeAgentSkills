import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.join(os.path.dirname(BASE_DIR), 'references')

def load_class_data(class_name):
    possible_names = [class_name]
    if class_name.endswith('_Class'):
        possible_names.append(class_name[:-6])
        
    for name in possible_names:
        file_path = os.path.join(REF_DIR, f"{name}.json")
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
    return None

def find_member_detail(class_name, target_member):
    current_name = class_name
    
    while current_name:
        data = load_class_data(current_name)
        if not data:
            break
            
        canonical_name = data.get('name', current_name)

        # Check Members
        members = data.get('members', {})
        if target_member in members:
            return members[target_member], "member", canonical_name
            
        # Check Methods
        methods = data.get('methods', {})
        if target_member in methods:
            return methods[target_member], "method", canonical_name
            
        current_name = data.get('inherits')
        
    return None, None, None

def print_detail(name, info, kind, source):
    print(f"\n=== {kind.capitalize()}: {name} ===")
    print(f"Source Class: {source}")
    # Use 'desc' instead of 'summary'
    print(f"Description: {info.get('desc', '')}")
    
    if kind == 'member':
        print(f"Type: {info.get('type')}")
        # Use 'readonly' instead of 'access'
        is_readonly = info.get('readonly', False)
        print(f"Read Only: {is_readonly}")
        
    elif kind == 'method':
        # Use 'signature' directly
        signature = info.get('signature', name)
        print(f"Signature: {signature}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python get_detail.py <ClassName> <MemberOrMethodName>")
    else:
        cls_name = sys.argv[1]
        mem_name = sys.argv[2]
        info, kind, source = find_member_detail(cls_name, mem_name)
        
        if info:
            print_detail(mem_name, info, kind, source)
        else:
            print(f"'{mem_name}' not found in '{cls_name}' or its parents.")
