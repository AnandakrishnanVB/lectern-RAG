# from sentence_transformers import SentenceTransformer
# import numpy as np

# documents = [
#     "Our refund policy: 30 days, full refund with receipt.",
#     "Shipping takes 3-5 business days for domestic orders.",
#     "We accept Visa, Mastercard, and PayPal.",
# ]


# model = SentenceTransformer('all-miniLM-L6-v2')
# embedding = model.encode(documents)

# refund_q = model.encode("Can i get my refund back")
# refund_a = embedding[0]
# shipping = embedding[1]

# def similarity(a,b):
#     return np.dot(a,b) / (np.linalg.norm(a) * (np.linalg.norm(b)))

# print("Question vs refund policy:",round(similarity(refund_q,refund_a),3))
# print("Question vs shipping policy:",round(similarity(refund_q,shipping),3))

import sqlite3

conn = sqlite3.connect("test.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS folders (
    id INTEGER PRIMARY KEY,
    path TEXT UNIQUE NOT NULL,
    tag TEXT
)
""")
conn.commit()

cur.execute("INSERT INTO folders (path,tag) VALUES (?,?)" , ("/note/biology","biology"))
cur.execute("INSERT INTO folders (path,tag) VALUES (?,?) ",("/note/maths","maths"))

cur.execute("DELETE FROM folders")
for row in cur.execute("SELECT * FROM folders"):
    print(row)