import argparse
from .database import Database


def main():
    parser = argparse.ArgumentParser(description='Import expense tracker JSON into SQLite')
    parser.add_argument('json_file')
    parser.add_argument('--db', default='expenses.sqlite3')
    args = parser.parse_args()
    count = Database(args.db).import_json(args.json_file)
    print(f'Imported {count} expenses into {args.db}')


if __name__ == '__main__':
    main()
