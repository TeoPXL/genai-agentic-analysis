import sqlite3

def search_products(product_name):
    conn = sqlite3.connect('products.db')
    cursor = conn.cursor()
    # Vulnerable to SQL Injection, similar to the previous user search
    # RAG should pick up on the "concatenation" pattern
    query = "SELECT * FROM products WHERE name LIKE '%" + product_name + "%'"
    cursor.execute(query)
    return cursor.fetchall()
