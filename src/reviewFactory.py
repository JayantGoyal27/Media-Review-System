from db import connection as conn

def InsertReview(mid,rating):
    with conn.cursor() as cur:
        cur.execute("INSERT INTO reviews (mediaID,rating) VALUES(%s,%s)",(mid,rating))
    # try:
    #     with conn.cursor() as cur:
    #         cur.execute("INSERT INTO reviews (mediaID,rating) VALUES(%s,%s)",(mid,rating))
    # except:
    #     pass
    # finally:
    conn.commit()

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
    def topK():
        pass

    @staticmethod
    def getRecomendation():
        pass

# a=reviewFactory.addReview(1114,6)
bulk=reviewFactory.bulkReview(file=r"src\reviews.txt")