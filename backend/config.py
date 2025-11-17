import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_NAME = os.getenv('DATABASE_NAME')
MONGODB_USERNAME_DEV = os.getenv('MONGODB_USERNAME_DEV')
MONGODB_PASSWORD_DEV = os.getenv('MONGODB_PASSWORD_DEV')
ENV = os.getenv('ENV')
CVE_API_KEY = os.getenv('CVE_API_KEY')

FRONTEND_BASE_URL = os.getenv('FRONTEND_BASE_URL')

# JWT settings
JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY')
ALGORITHM = os.getenv('ALGORITHM', 'HS256')
TOKEN_EXPIRY_MINUTES = float(os.getenv("TOKEN_EXPIRY_MINUTES", "10"))
REFRESH_TTL_DAYS = int(os.getenv("REFRESH_TTL_DAYS", "7"))
