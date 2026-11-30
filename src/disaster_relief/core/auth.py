from .database import DatabaseManager

class AuthenticationManager:
    def __init__(self, db=None):
        self.db = db or DatabaseManager()
        self.current_user = None
    def login(self,email,password):
        self.current_user=self.db.authenticate_user(email,password)
        return self.current_user
    def logout(self): self.current_user=None
    def register_user(self,*args): return self.db.register('user',*args)
    def register_volunteer(self,*args): return self.db.register('volunteer',*args)
