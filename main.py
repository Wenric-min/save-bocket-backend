from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from database import engine
import models, schemas
from sqlalchemy.orm import Session
from database import get_db
from datetime import datetime, timedelta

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

@app.post("/login")
def login(user: schemas.UserLogin, db: Session = Depends(get_db)):
    # 1. DB에서 프론트가 보낸 login_id와 똑같은 유저를 찾습니다.
    db_user = db.query(models.User).filter(models.User.login_id == user.login_id).first()
    
    # 2. 유저가 없거나, 비밀번호가 틀리면 에러를 던집니다.
    if not db_user or db_user.password != user.password:
        raise HTTPException(status_code=400, detail="아이디 또는 비밀번호가 틀렸습니다.")
    
    # 3. 무사히 통과하면 프론트엔드에게 유저 정보를 줍니다.
    return {
        "message": "로그인 성공",
        "user_id": db_user.user_id,
        "login_id": db_user.login_id,
        "is_owner": db_user.is_owner
    }

#---------------------------------------------더미-----------------------------------
@app.get("/dummy-setup")
def setup_dummy_data(db: Session = Depends(get_db)):
    try:
        # 1. 예약 내역부터 지우고 빵, 가게 지우기
        db.query(models.Order).delete()
        db.query(models.Product).delete()
        db.query(models.Store).delete()
        db.commit()

        # 2. 사장님 세팅
        boss = db.query(models.User).filter(models.User.login_id == "boss_dummy").first()
        if not boss:
            boss = models.User(login_id="boss_dummy", password="123", is_owner=True)
            db.add(boss)
            db.commit()
            db.refresh(boss)

        # 3. 매지리 3대장 (카테고리를 아예 이름표에 붙여버립니다!)
        dummy_data = [
            {"store": "GS25 원주연대점", "loc": "매지리 1934", "name": "[편의점] 마감 혜자 도시락", "orig": 5000, "disc": 2500},
            {"store": "뚜레쥬르 원주연세대점", "loc": "연세대길 1", "name": "[베이커리] 샌드위치 2종 세트", "orig": 6500, "disc": 3500},
            {"store": "샐러데이즈 원주연세대점", "loc": "연세대길 1", "name": "[도시락/식당] 연어 샐러드", "orig": 8000, "disc": 4000}
        ]

        for data in dummy_data:
            store = models.Store(owner_id=boss.user_id, name=data["store"], location=data["loc"])
            db.add(store)
            db.commit()
            db.refresh(store)

            product = models.Product(
                store_id=store.store_id,
                name=data["name"], # "[편의점] 마감 혜자 도시락" 처럼 저장됨
                original_price=data["orig"],
                discount_price=data["disc"],
                stock_quantity=5,
                pickup_deadline=datetime.utcnow() + timedelta(hours=2)
            )
            db.add(product)
        
        db.commit()
        return {"message": "매지리 상권 3대장 세팅 완료! 🚀"}
    
    except Exception as e:
        # 에러가 나면 서버가 뻗지 않고, 무엇이 문제인지 친절하게 알려줍니다.
        db.rollback()
        return {"error": f"서버 에러 원인: {str(e)}"}

# 2. 학생 화면에 뿌려줄 '재고 남은' 마감 상품 리스트 조회
@app.get("/products", response_model=list[schemas.ProductResponse])
def get_products(db: Session = Depends(get_db)):
    # 재고가 0보다 큰 상품만 가져옴
    return db.query(models.Product).filter(models.Product.stock_quantity > 0).all()

# 3. 예약하기 (핵심 비즈니스 로직)
@app.post("/orders", response_model=schemas.OrderResponse)
def create_order(order: schemas.OrderCreate, db: Session = Depends(get_db)):
    # 빵이 진짜 있는지, 재고는 충분한지 확인
    product = db.query(models.Product).filter(models.Product.product_id == order.product_id).first()
    if not product or product.stock_quantity < order.quantity:
        raise HTTPException(status_code=400, detail="재고가 부족합니다.")
    
    # 재고 차감 후 주문서(Order) DB에 저장
    product.stock_quantity -= order.quantity
    new_order = models.Order(customer_id=order.customer_id, product_id=order.product_id, quantity=order.quantity)
    
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    return new_order

#내 예약 가져오기
@app.get("/my-orders/{customer_id}")
def get_my_orders(customer_id: int, db: Session = Depends(get_db)):
    # 주문(Order)과 상품(Product) 테이블을 합쳐서(Join) 가져옵니다.
    # 이렇게 해야 주문 번호뿐만 아니라 '상품 이름', '가격' 등을 한 번에 보여줄 수 있습니다.
    orders = db.query(models.Order, models.Product)\
               .join(models.Product, models.Order.product_id == models.Product.product_id)\
               .filter(models.Order.customer_id == customer_id)\
               .all()
    
    result = []
    for order, product in orders:
        result.append({
            "order_id": order.order_id,
            "product_name": product.name,
            "quantity": order.quantity,
            "total_price": product.discount_price * order.quantity,
            "status": order.status,
            "pickup_deadline": product.pickup_deadline.strftime("%Y-%m-%d %H:%M")
        })
    return result

#예약 취소하기
@app.delete("/orders/{order_id}")
def delete_order(order_id: int, db: Session = Depends(get_db)):
    # 1. 취소할 예약 건을 찾습니다.
    order = db.query(models.Order).filter(models.Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="예약 내역을 찾을 수 없습니다.")
    
    # 2. 취소된 만큼 상품 재고를 다시 채워줍니다.
    product = db.query(models.Product).filter(models.Product.product_id == order.product_id).first()
    if product:
        product.stock_quantity += order.quantity
    
    # 3. 예약 내역을 삭제합니다.
    db.delete(order)
    db.commit()
    
    return {"message": "예약이 취소되었으며 재고가 복구되었습니다."}