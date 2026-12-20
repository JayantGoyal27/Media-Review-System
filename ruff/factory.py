from db import connection as conn
from abc import ABC, abstractmethod
import psycopg2

class Media(ABC):
    type_name = None

    def __init__(self, name):
        self.name = name

    @abstractmethod
    def save(self):
        """Insert this media into the database."""

    def delete(self):
        pass

        
class Movie(Media):
    type_name = "movie"
    def save(self):
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO movie (name,genre) VALUES (%s,%s)",
                    (self.name.lower(), self.type_name),
                )
        except psycopg2.errors.UniqueViolation as e:
            print(e)
        conn.commit()

    def delete(self):
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM movie WHERE name=%s",(self.name,))
        except:
            pass
        finally:
            conn.commit()

class Song(Media):
    type_name = "song"

    def save(self):
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO songs (name, genre) VALUES (%s, %s)",
                (self.name, self.type_name),
            )
        conn.commit()

    def delete(self):
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM songs WHERE name=%s",(self.name,))
        except:
            pass
        finally:
            conn.commit()



class WebShow(Media):
    type_name = "webshow"

    def save(self):
        
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO shows (name, genre) VALUES (%s, %s)",
                (self.name, self.type_name),
            )
        conn.commit()

    def delete(self):
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM shows WHERE name=%s",(self.name,))
        except:
            pass
        finally:
            conn.commit()



class MediaFactory:
    _registry = {
        "MOVIE": Movie,
        "SONG": Song,
        "WEBSHOW": WebShow,
    }

    @staticmethod
    def createMedia(name, type):
        try:
            media_class = MediaFactory._registry[type.upper()]
        except KeyError:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")
        return media_class(name)

    @staticmethod
    def deleteMedia(name, type):
        try:
            media_class=MediaFactory._registry[type.upper()]
        except KeyError:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")
        return media_class(name)



# media = MediaFactory.createMedia("saiyaara", "movie")
# media.save()

def bulkListing(movies):
    for m,g in movies.items():
        media=MediaFactory.createMedia(m,g)
        media.save()

movies = {
    "Inception": "movie",
    "Interstellar": "movie",
    "The Dark Knight": "movie",
    "Shape of You": "song",
    "Blinding Lights": "song",
    "Kesariya": "song",
    "Stranger Things": "webshow",
    "Money Heist": "webshow",
    "The Boys": "webshow"
}


bulkListing(movies)
m=MediaFactory.deleteMedia("inception","movie")
m.delete()

# THIS IS A ANOTHER WAY :

# def movieCreater(name):
#     with conn.cursor() as cur:
#         cur.execute(
#             "INSERT INTO movie (name) VALUES (%s)",
#             (name,),
#         )
#     conn.commit()
#     print("media is added to database")

# def movieGet():
#     with conn.cursor() as cur:
#         cur.execute("SELECT * FROM movie")
#         rows=cur.fetchall()
#         for i in rows:
#             print(i)
#     conn.commit()

# def songCreater(name):
#     with conn.cursor() as cur:
#         cur.execute(
#             "INSERT INTO media (name, type) VALUES (%s, %s)",
#             (name, "movie"),
#         )
#     conn.commit()
#     print("media is added to database")


# def webshowCreater(name):
#     with conn.cursor() as cur:
#         cur.execute(
#             "INSERT INTO media (name, type) VALUES (%s, %s)",
#             (name, "movie"),
#         )
#     conn.commit()
#     print("media is added to database")


# class mediaFactory:

#     @staticmethod
#     def createMedia(name,type):
#         if type.upper()=="MOVIE":
#             return movieCreater(name)
#             # return movie.set(name)
#         elif type.upper()=="SONG":
#             return songCreater(name)
#         elif type.upper()=="WEBSHOW":
#             return webshowCreater(name)
#         else:
#             raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")

#     @staticmethod
#     def getMedia(type):
#         if type.upper()=="MOVIE":
#             return movieGet()
#         elif type.upper()=="SONG":
#             pass
#         elif type.upper()=="WEBSHOW":
#             pass
#         else:
#             raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")

# m=mediaFactory.createMedia("saiyaara","movie")
# n=mediaFactory.getMedia("movie")