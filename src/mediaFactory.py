from db import connection as conn
import psycopg2

def setMedia(name,genre):
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO media(name,genre) values (%s,%s)",(name,genre))
    except psycopg2.errors.UniqueViolation as e:
        print("media already contain this value")
    finally:
        conn.commit()

def deleteMedia(name,genre):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM media WHERE name=%s AND genre=%s",(name.lower(),genre.lower()))
    conn.commit()

def fetchmedia(genre):
    with conn.cursor() as cur:
        cur.execute(t"SELECT * FROM {genre:i}")
        media=cur.fetchall()
        return media
    
class MediaFactory:
    

    @staticmethod
    def createMedia(name, genre):
        try:
            return setMedia(name.lower(),genre.lower())
        except KeyError:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {genre}")
        

    @staticmethod
    def deleteMedia(name, genre):
        try:
            return deleteMedia(name,genre)
        except KeyError:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")

    @staticmethod
    def lists():
        medias=["movies","songs","webshows"]
        for media in medias:
            print(fetchmedia(media))

    
        
# media = MediaFactory.createMedia("saiyaara", "movie")
# delmedia=MediaFactory.deleteMedia("saiyaara","movie")
MediaFactory.lists()
