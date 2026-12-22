import csv, os, re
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

def guessDecimalSign(prices):
    # "1.299" alone can mean both, so the whole list decides: one or two digits at the end are cents
    for text in prices:
        found = re.search(r'([.,])\d{1,2}\D*$', text)
        if found: return found.group(1)
    return '.'

def parsePrice(text, decimalSign='.'):
    text = text.replace('EUR', '').replace('€', '').strip()
    thousandsSign = ',' if decimalSign == '.' else '.'
    text = text.replace(thousandsSign, '').replace(decimalSign, '.')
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
    rows = [row for row in rows if len(row) >= len(header)]
    decimalSign = guessDecimalSign([row[price] for row in rows])
    count = 0
    for row in rows:
        store.put(row[number].strip(), cleanName(row[name]), parsePrice(row[price], decimalSign), supplierOf(path))
        count = count + 1
    f.close()
    return count
