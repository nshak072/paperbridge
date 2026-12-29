import sqlite3
from config import zotero_database

def get_references():
        
    #database_path = Path.home() / "Zotero" / "zotero.sqlite"

    #print(database_path) diagnostic to delete
    #print(database_path.is_file()) diagnostic to delete

    connection = sqlite3.connect(
        zotero_database.as_uri() + "?mode=ro",
        uri = True
    )

    cursor = connection.cursor()

    cursor.execute("""
        SELECT  itemData.itemID,
                creators.lastName,
                MAX(CASE
                    WHEN fieldsCombined.fieldname = 'title'
                    THEN itemDataValues.value
                END) AS title,
                MAX(CASE
                    WHEN fieldsCombined.fieldName = 'date'
                    THEN itemDataValues.value
                END) AS date
        FROM itemData
        JOIN fieldsCombined 
            ON itemData.fieldID = fieldsCombined.fieldID 
        JOIN itemDataValues 
            ON itemData.valueID = itemDataValues.valueID
        JOIN itemCreators
            ON itemCreators.itemID = itemData.itemID
        JOIN creators
            ON itemCreators.creatorID = creators.creatorID
        WHERE fieldsCombined.fieldName IN ('title', 'date') 
            AND itemCreators.orderIndex = 0
        GROUP BY itemData.itemID, creators.lastName
        ORDER BY itemData.itemID DESC
    """)

    #print([column[0] for column in cursor.description]) to delete

    rows = cursor.fetchall()
    papers = {}

    for row in rows:
        item_id, author, title, date = row

        year = date[:4] if date else "Unknown"

        papers[item_id] = {
            "author": author,
            "year": year,
            "title": title
        }

        #print(author, year, title)

    connection.close()

    return papers

if __name__ == "__main__":
    papers = get_references()

    print(papers[585])
    print(len(papers))