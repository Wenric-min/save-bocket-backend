from pydantic import BaseModel, model_validator
from typing import Optional
from enum import Enum

class RoleType(str, Enum):
    CONSUMER = "CONSUMER"
    OWNER = "OWNER"

# 1. 프론트엔드에서 회원가입할 때 보내야 하는 데이터 (Request)
class UserCreate(BaseModel):
    login_id: str
    password: str
    password_confirm: str
    phone: Optional[str] = None
    role_type: RoleType  
    business_number: Optional[str] = None

    # 마법의 검증 로직 (데이터가 들어올 때 자동 실행됨)
    @model_validator(mode='after')
    def validate_signup(self) -> 'UserCreate':
        # 1. 비밀번호 일치 확인
        if self.password != self.password_confirm:
            raise ValueError('비밀번호가 일치하지 않습니다.')
            
        # 2. 사장님으로 가입하는데 사업자번호를 안 적었을 경우 차단
        if self.role_type == RoleType.OWNER and not self.business_number:
            raise ValueError('사업자 가입 시 사업자등록번호는 필수입니다.')
            
        return self

# 2. 백엔드에서 프론트엔드로 돌려줄 데이터 (Response)
# 보안을 위해 password는 빼고 돌려줍니다.
class UserResponse(BaseModel):
    user_id: int
    login_id: str
    is_owner: bool
    business_number: Optional[str] = None

    class Config:
        from_attributes = True  # DB 모델(SQLAlchemy)을 Pydantic으로 자동 변환해주는 마법의 옵션

class UserLogin(BaseModel):
    login_id: str
    password: str

# schemas.py 맨 아래에 추가

class ProductResponse(BaseModel):
    product_id: int
    store_id: int
    name: str
    original_price: int
    discount_price: int
    stock_quantity: int
    # 시간은 문자열로 변환되어 전송됨
    
    class Config:
        from_attributes = True

class OrderCreate(BaseModel):
    customer_id: int
    product_id: int
    quantity: int

class OrderResponse(BaseModel):
    order_id: int
    status: str

    class Config:
        from_attributes = True