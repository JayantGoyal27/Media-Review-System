from db import connection as conn


class user:
    def __init__(self,username,password):
        self._username=username
        self._password=password
        self._id=None

    def addUser(self):
        with conn.cursor() as cur:
            cur.execute(t"SELECT username FROM users WHERE username={self._username}")
            if cur.fetchone() is not None:
                raise ValueError("PLEASE CHOOSE A DIFFERENT USERNAME | ALREADY TAKEN")
            else:
                cur.execute(t"INSERT INTO users(username,password) VALUES ({self._username},{self._password}) RETURNING id")
                self._id=cur.fetchone()[0]
        conn.commit()
        return self._id

    def checkValidity(self):
        
        with conn.cursor() as cur:
            cur.execute(t"SELECT id,password FROM users WHERE username={self._username}")
            if cur.rowcount ==0:
                raise ValueError("USER NOT FOUND")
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

    def deleteUser(self):
        
        if not self.checkValidity():
            raise ValueError("YOU HAVE NOT ENTERED CORRECT DETAILS")

        with conn.cursor() as cur:
            cur.execute(
                t"""DELETE FROM users
                    WHERE username={self._username}
                    AND password={self._password}"""
            )

        conn.commit()
        print("USER DELETED")


arpit=user("arpit","arpit.123")
arpit.addUser()
print(arpit._id)
# arpit.deleteUser()
# jayant=user("jayant","Jayant.123")
# print(jayant.checkValidity())
# jayant.fetchReview()