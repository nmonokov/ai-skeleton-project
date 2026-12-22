import csv, os
from .store import Store

SEPARATORS = {';': 0, ',': 0, '\t': 0}

def guessSeparator(line):
    counts = {}
    for s in SEPARATORS:
        counts[s] = line.count(s)
    best = ','
    for s in counts:
        if counts[s] > counts[best]: best = s
    return best


def cleanName( name ):
    # some lists have double blanks
    while '  ' in name:
        name = name.replace('  ', ' ')
    return name.strip()

def parsePrice(text):
    text = text.replace('EUR', '').replace('€', '').strip()
    if ',' in text and '.' in text:
        text = text.replace(',', '')       # 1,299.00
    text = text.replace(',', '.')
    return round(float(text), 2)


def supplierOf(path):
    return os.path.splitext(os.path.basename(path))[0]

def oldImport(path):
    # was used for the lists on floppy disk
    result = []
    for line in open(path):
        result.append(line.split('|'))
    return result

def importFile(path, store):
    f = open(path, encoding='utf-8-sig', newline='')
    first = f.readline()
    f.seek(0)
    rows = csv.reader(f, delimiter=guessSeparator(first))
    header = [ h.strip().lower() for h in next(rows) ]
    number = header.index('number')
    name = header.index('name')
    price = header.index('price')
    count = 0
    for row in rows:
        if len(row) < len(header): continue
        store.put(row[number].strip(), cleanName(row[name]), parsePrice(row[price]), supplierOf(path))
        count = count + 1
    f.close()
    return count
