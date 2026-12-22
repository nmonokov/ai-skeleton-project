import json, os

class Store:
    def __init__(self, path):
        self.path = path
        self.articles = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.articles = json.load(f)

    def put(self, number, name, price, supplier):
        self.articles[number] = {"number": number, "name": name, "price": price, "supplier": supplier}

    def get(self, number):
        return self.articles.get(number)

    def all(self):
        return [self.articles[k] for k in sorted(self.articles)]

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.articles, f, indent=1, ensure_ascii=False)
