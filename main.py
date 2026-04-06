from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine
import models
import models, schemas
from sqlalchemy.orm import Session
from database import get_db
from fastapi import Depends 

# 추가: DB 테이블 자동 생성 (SQLite 파일이 없으면 새로 만듭니다)
models.Base.metadata.create_all(bind=engine)

# 1. FastAPI 앱 초기화 및 Swagger 문서 셋업
app = FastAPI(
    title="Save Basket MVP API",
    description="원주 마감할인 픽업 플랫폼 '세이브 바스켓' API 문서",
    version="1.0.0"
)

# 2. CORS (Cross-Origin Resource Sharing) 에러 방어벽 해제
# 프론트엔드(React 등)에서 오는 모든 요청을 허용합니다.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # MVP 단계이므로 개발 편의를 위해 모든 도메인 허용
    allow_credentials=True,
    allow_methods=["*"], # GET, POST, PUT, DELETE 등 모든 메서드 허용
    allow_headers=["*"], # 모든 헤더 허용
)

# 3. 서버 정상 작동 확인용 테스트 API
@app.get("/")
def read_root():
    return {"message": "세이브 바스켓 백엔드 서버가 성공적으로 실행되었습니다!"}

@app.post("/users", response_model=schemas.UserResponse)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    # 1. 프론트가 보낸 데이터(user)를 DB 모델(models.User)로 변환
    db_user = models.User(
        login_id=user.login_id,
        password=user.password, # (MVP니까 일단 암호화 없이 평문으로 저장!)
        phone=user.phone,
        business_number=user.business_number,
        is_owner=False
    )
    
    # 2. DB에 데이터 넣고(add), 확정짓고(commit), 최신 상태로 새로고침(refresh)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # 3. 프론트엔드에게 방금 가입된 유저 정보를 던져줌
    return db_user