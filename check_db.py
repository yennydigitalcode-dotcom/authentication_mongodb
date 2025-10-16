from sqlalchemy import inspect
from config import engine

inspector = inspect(engine)

print("📋 TABLAS EN LA BASE DE DATOS:")
print("=" * 50)
for table in inspector.get_table_names():
    print(f"✅ {table}")

print("\n📊 COLUMNAS EN LA TABLA 'users':")
print("=" * 50)
for column in inspector.get_columns('users'):
    print(f"  - {column['name']}: {column['type']}")

print("\n📊 COLUMNAS EN 'email_verification_tokens':")
print("=" * 50)
try:
    for column in inspector.get_columns('email_verification_tokens'):
        print(f"  - {column['name']}: {column['type']}")
except Exception as e:
    print(f"❌ Error: {e}")