from db import connection as conn
import csv

def InsertReview(uid,mid,rating,comments):
    try:
        with conn.cursor() as cur:
            cur.execute(
                t"INSERT INTO reviews (userid,mediaid,ratings,comments) VALUES ({uid},{mid},{rating},{comments})"
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

def fetchReviews(media:str=None,k:int=None):
    try:
        with conn.cursor() as cur:
            cur.execute(t"SELECT id from media where name={media}")
            ids = [row[0] for row in cur.fetchall()]
            cur.execute(
                "SELECT ratings,comments FROM reviews WHERE mediaid = ANY(%s) limit %s",
                (ids,k)
            )
            reviews= cur.fetchall()
            return reviews
            # reviews=[row for row in cur.fetchall()]
            # print(reviews)
    except Exception:
        conn.rollback()
        raise

class reviewFactory:

    @staticmethod
    def addReview(uid,mid,rating,comments):
        InsertReview(uid,mid,rating,comments)

    @staticmethod
    def bulk_review(file):
        with open(file, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            for row_number, row in enumerate(reader, start=1):
                if not row:
                    continue
                try:
                    uid, mid, rating, comment = row
                    uid = int(uid)
                    mid = int(mid)
                    rating = int(rating)
                    if not 0 <= rating <= 5:
                        raise ValueError("RATING MUST BE BETWEEN 0-5")
                    reviewFactory.addReview(uid, mid, rating, comment)
                except ValueError as e:
                    print(f"Invalid data at row {row_number}: {e}")
    
    @staticmethod
    def topK(media, k=None):
        return fetchReviews(media,k)

    @staticmethod
    def getRecomendation():
        pass

# a=reviewFactory.addReview(1111,11111,5,"good")
# reviewFactory.topK("saiyaara")
# bulk=reviewFactory.bulk_review(file=r"src\reviews.txt")