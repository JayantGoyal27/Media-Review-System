from db import connection as conn
from abc import ABC, abstractmethod

class Media(ABC):
    type_name = None

    def __init__(self, name):
        self.name = name

    @abstractmethod
    def save(self, cur):
        """Insert this media into the database."""


class Movie(Media):
    type_name = "movie"
    def save(self, cur):
        cur.execute(
            "INSERT INTO movie (name) VALUES (%s)",
            (self.name, ),
        )


class Song(Media):
    type_name = "song"

    def save(self, cur):
        cur.execute(
            "INSERT INTO movie (name, type) VALUES (%s, %s)",
            (self.name, self.type_name),
        )


class WebShow(Media):
    type_name = "webshow"

    def save(self, cur):
        cur.execute(
            "INSERT INTO movie (name, type) VALUES (%s, %s)",
            (self.name, self.type_name),
        )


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



media = MediaFactory.createMedia("saiyaara", "movie")
with conn.cursor() as cur:
    media.save(cur)
conn.commit()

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