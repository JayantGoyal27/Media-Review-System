from abc import ABC, abstractmethod
from db import connection as conn



def movieCreater(name):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO media (name, type) VALUES (%s, %s)",
            (name, "movie"),
        )
    conn.commit()
    print("media is added to database")

def songCreater(name):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO media (name, type) VALUES (%s, %s)",
            (name, "movie"),
        )
    conn.commit()
    print("media is added to database")


def webshowCreater(name):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO media (name, type) VALUES (%s, %s)",
            (name, "movie"),
        )
    conn.commit()
    print("media is added to database")



class mediaFactory:
    @staticmethod
    def createMedia(name,type):
        if type.upper()=="MOVIE":
            return movieCreater(name)
        elif type.upper()=="SONG":
            return songCreater(name)
        elif type.upper()=="WEBSHOW":
            return webshowCreater(name)
        else:
            raise ValueError(f"YOU HAVE INPUTED A WRONG TYPE: {type}")

m=mediaFactory.createMedia("saiyaara","movie")