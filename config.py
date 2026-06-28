import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-key-insegura')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///consultorio.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

class ConfigDesarrollo(Config):
    DEBUG = True

class ConfigProduccion(Config):
    DEBUG = False

config = {
    'development': ConfigDesarrollo,
    'production': ConfigProduccion,
    'default': ConfigDesarrollo
}