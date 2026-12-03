"""Inspect catalog problems and cross-language execution evidence."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.catalog import PROBLEMS
import json

print(f"Total problems in catalog: {len(PROBLEMS)}")
for i, p in enumerate(PROBLEMS):
    print(f"{i+1:2d}. {p['id']:<38} | {p.get('category', 'unknown'):<16} | {p.get('difficulty', 'unknown'):<8} | {p.get('function_name', 'unknown')}")
