import os
from app import analyze_single

class DummyFile:
    def __init__(self, name):
        self.name = name
        
# Create dummy resume
with open("dummy.txt", "w") as f:
    f.write("This is a software engineer with python and java experience.")
    
try:
    print("Testing analyze_single...")
    res = analyze_single("dummy.txt", "Looking for a software engineer with python and java.")
    print("Success!", len(res), "items returned.")
except Exception as e:
    import traceback
    traceback.print_exc()
