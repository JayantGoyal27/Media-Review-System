from db import connection as conn
import psycopg2

def setMedia(name,category):
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO media(name,category) values (%s,%s)",(name,category))
    except psycopg2.errors.UniqueViolation as e:
        print("media already contain this value")
    finally:
        conn.commit()

def deleteMedia(name,category):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM media WHERE name=%s AND category=%s",(name.lower(),category.lower()))
    conn.commit()

class MediaFactory:
    

    @staticmethod
    def createMedia(name, category):
        try:
            return setMedia(name.lower(),category.lower())
        except KeyError:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {category}")
        

    @staticmethod
    def deleteMedia(name, category):
        try:
            return deleteMedia(name,category)
        except KeyError:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")

    
        



media = MediaFactory.createMedia("saiyaara", "movie")
delmedia=MediaFactory.deleteMedia("saiyaara","movie")
