from db import connection as conn


class user:
    def __init__(self,username,password):
        self._username=username
        self._password=password
        self._id=None

    def checkValidity(self):
        
        with conn.cursor() as cur:
            cur.execute(t"SELECT id,password FROM users WHERE username={self._username}")
            self._id,psword=cur.fetchone()
            if psword==self._password:
                return True
            else:
                raise ValueError("PLEASE ENTER CORRECT PASSWORD OR USERNAME")

    def fetchReview(self):
        with conn.cursor() as cur:
            cur.execute(t"""SELECT m.name as medianame, r.ratings as ratings, r.comments as comments
                            FROM reviews as r JOIN media as m ON r.mediaid = m.id
                            where r.userid = {self._id}
                        """)
            reviews=cur.fetchall()
            for i in reviews:
                print(i)


jayant=user("jayant","Jayant.123")
print(jayant.checkValidity())
jayant.fetchReview()