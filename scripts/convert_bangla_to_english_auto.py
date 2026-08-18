#!/usr/bin/env python3
"""
Repository-wide Bengali -> English replacer for common UI and model strings.
Creates .bak backups before overwriting files. Only targets text files with
extensions: .py, .html, .md, .txt, .css, .js.

Run: python scripts/convert_bangla_to_english_auto.py
"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(__file__))
TARGET_EXTS = {'.py', '.html', '.md', '.txt', '.css', '.js'}

# Longer phrases first to avoid partial collisions
REPLACEMENTS = [
    # phrases
    (r'ইস্যুর তারিখ', 'Issue Date'),
    (r'ইস্যুকারী', 'Issued By'),
    (r'প্রাপক', 'Receiver'),
    (r'বকেয়া', 'Due'),
    (r'আংশিক', 'Partial'),
    (r'পূর্ণ', 'Paid'),
    (r'স্টক রিকোয়েস্ট', 'Stock Request'),
    (r'স্টক রিকোয়েস', 'Stock Request'),
    (r'স্টক অ্যাপ্রুভ', 'Stock Approve'),
    (r'স্টক', 'Stock'),
    (r'ইনভয়েস', 'Invoice'),
    (r'ইনভয়েসে', 'Invoice'),
    (r'প্রোডাক্ট', 'Product'),
    (r'ক্যাটাগরি', 'Category'),
    (r'লোকেশন', 'Location'),
    (r'বিভাগ', 'Division'),
    (r'জেলা', 'District'),
    (r'এলাকা', 'Area'),
    (r'অর্ডার', 'Order'),
    (r'শপ', 'Shop'),
    (r'ডিলার', 'Dealer'),
    (r'সেলার', 'Seller'),
    (r'অ্যাডমিন', 'Admin'),
    (r'পেমেন্ট', 'Payment'),
    (r'নোটিফিকেশন', 'Notification'),
    (r'প্রোফাইল', 'Profile'),
    (r'পরিমাণ', 'Quantity'),
    (r'দাম', 'Price'),
    (r'মোট', 'Total'),
    (r'ইমেইল', 'Email'),
    (r'ঠিকানা', 'Address'),
    (r'নাম', 'Name'),
    (r'তারিখ', 'Date'),
    (r'সাবমিট', 'Submit'),
    (r'অপেক্ষমান', 'Pending'),
    (r'অ্যাপ্রুভ', 'Approve'),
    (r'রিজেক্ট', 'Reject'),
    (r'পেন্ডিং', 'Pending'),
    (r'সম্পন্ন', 'Completed'),
    (r'বিক্রয়', 'Sales'),
    (r'ইটেম', 'Item'),
    (r'কোনো', 'Any'),
]

# compile regexes for whole word replacement where applicable
COMPILED = [(re.compile(r'\b' + pat + r'\b', flags=re.UNICODE), rep) for pat, rep in REPLACEMENTS]

changed_files = []
errors = []

for dirpath, dirnames, filenames in os.walk(ROOT):
    # skip virtual env and backups and .git
    skip_parts = ('venv', '.venv', '.git', 'backups', 'media')
    if any(part in dirpath for part in skip_parts):
        continue
    for fname in filenames:
        _, ext = os.path.splitext(fname)
        if ext.lower() not in TARGET_EXTS:
            continue
        fpath = os.path.join(dirpath, fname)
        try:
            with io.open(fpath, 'r', encoding='utf-8') as f:
                text = f.read()
        except Exception:
            # skip binary or unreadable files
            continue
        new_text = text
        for regex, rep in COMPILED:
            new_text = regex.sub(rep, new_text)
        # also do simple direct replacements for any remaining exact matches (non-word boundaries)
        for pat, rep in REPLACEMENTS:
            if pat in new_text:
                new_text = new_text.replace(pat, rep)
        if new_text != text:
            # backup
            bak = fpath + '.bak'
            try:
                if not os.path.exists(bak):
                    with io.open(bak, 'w', encoding='utf-8') as f:
                        f.write(text)
                with io.open(fpath, 'w', encoding='utf-8') as f:
                    f.write(new_text)
                changed_files.append(fpath)
                print('Updated:', fpath)
            except Exception as e:
                errors.append((fpath, str(e)))

print('\nSummary:')
print('Files updated:', len(changed_files))
if changed_files:
    for p in changed_files[:100]:
        print(' -', os.path.relpath(p, ROOT))
if errors:
    print('Errors:', errors)
print('\nBackups (*.bak) created next to modified files. Review changes and run tests.')
