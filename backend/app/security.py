from argon2 import PasswordHasher

# One Argon2id hasher (library defaults) shared by registration and login.
password_hasher = PasswordHasher()
