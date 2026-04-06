from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# SQLite 데이터베이스 파일 주소 (프로젝트 폴더 안에 savebasket.db 파일이 자동 생성됨)
SQLALCHEMY_DATABASE_URL = "sqlite:///./savebasket.db"

# DB 엔진 생성 (SQLite는 동시에 여러 쓰레드가 접근하는 것을 막기 위해 check_same_thread 옵션을 꺼줍니다)
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# DB에 접속하는 세션(작업 단위)을 만들어주는 공장
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 모든 모델(테이블)이 상속받을 뼈대 클래스
Base = declarative_base()

# API가 호출될 때마다 DB 세션을 열고 닫아주는 의존성 함수
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()