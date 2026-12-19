from db import connection as conn

def InsertReview(mid,rating):
    with conn.cursor() as cur:
        # cur.execute("INSERT INTO reviews (mediaID,rating) VALUES(%s,%s)",(mid,rating))
        cur.execute(t"INSERT INTO reviews (mediaID,rating) VALUES({mid},{rating})")
    # try:
    #     with conn.cursor() as cur:
    #         cur.execute("INSERT INTO reviews (mediaID,rating) VALUES(%s,%s)",(mid,rating))
    # except:
    #     pass
    # finally:
    conn.commit()

def fetchReviews(media:str=None):
    with conn.cursor() as cur:
        # cur.execute(t"""
        #             SELECT id FROM movie WHERE name = {media}
        #             UNION
        #             SELECT id FROM songs WHERE name = {media}
        #             UNION
        #             SELECT id FROM shows WHERE name = {media};
        #         """)
        cur.execute(t"SELECT id from media where name={media}")
        ids = [row[0] for row in cur.fetchall()]
        print(ids)
        cur.execute(
            "SELECT rating FROM reviews WHERE mediaid = ANY(%s)",
            (ids,)
        )
        reviews=[row[0] for row in cur.fetchall()]
        print(reviews)

class reviewFactory:

    @staticmethod
    def addReview(mid,rating):
        return InsertReview(mid,rating)

    @staticmethod
    def bulkReview(file):
        with open(file) as f:
            lines = (line for line in f)
            listline = (s.strip().split(",") for s in lines)
            for mid, rating in listline:
                reviewFactory.addReview(int(mid), int(rating))
    
    @staticmethod
    def topK(media):
        fetchReviews(media)

    @staticmethod
    def getRecomendation():
        pass

# a=reviewFactory.addReview(1114,6)
reviewFactory.topK("saiyaara")
# bulk=reviewFactory.bulkReview(file=r"src\reviews.txt")