"""Generate all 26 PDF resumes for compose_results targets."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from src.cv_generator import generate_resume

with open("data/compose_results.json") as f:
    targets = json.load(f)

results = {}
for t in targets:
    role = t.get("role_mentioned", "Product Manager")
    company = t.get("company", "Unknown")
    research = t.get("research")
    path = generate_resume(role, company, research)
    results[t["email"]] = path
    print(f"  {company} -> {os.path.basename(path)}")

print(f"\nGenerated {len(results)} resumes in data/resumes/")
