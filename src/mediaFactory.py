from db import connection as conn
import psycopg

def setMedia(name,genre):
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO media(name,genre) values (%s,%s)",(name,genre))
    except psycopg.errors.UniqueViolation as e:
        print("media already contain this value")
    finally:
        conn.commit()

def deleteMedia(name,genre):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM media WHERE name=%s AND genre=%s",(name.lower(),genre.lower()))
    conn.commit()

def fetchmedia(genre):
    with conn.cursor() as cur:
        print(f"{genre.upper()}:")
        cur.execute(t"SELECT * FROM {genre:i}")
        media=cur.fetchall()
        for mid, name, rating in media:
            if rating is not None:
                print(f"ID: {mid} | Name: {name} | Rating: {rating:.2f}")
            else:
                print(f"ID: {mid} | Name: {name} | Rating: {rating}")
    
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
            fetchmedia(media)

    @staticmethod
    def medialist(genre):
        fetchmedia(genre)
    
        
# media = MediaFactory.createMedia("saiyaara", "movie")
# delmedia=MediaFactory.deleteMedia("saiyaara","movie")
# MediaFactory.lists()
