from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os
from dotenv import load_dotenv

# 1. Load variables from the .env file
load_dotenv()

# 2. Get the database URL
DATABASE_URL = os.getenv("MYSQL_DB_URL")

# Check if URL was loaded correctly
if not DATABASE_URL:
    raise ValueError("❌ DATABASE_URL is missing! Check your .env file.")

# 3. Create the Database Engine
# (pool_recycle prevents connection timeouts)
engine = create_engine(DATABASE_URL, pool_recycle=3600)

# 4. Create the Session Factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 5. Base class for your models
Base = declarative_base()