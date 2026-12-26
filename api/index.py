import os
import secrets
import string
from datetime import datetime, timedelta, timezone, date
from typing import Optional

import jwt
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlalchemy import (
    create_engine, Column, BigInteger, String, Text, Boolean,
    Integer, Date, DateTime, Numeric, ForeignKey, TIMESTAMP, Enum, func
)
from sqlalchemy.orm import sessionmaker, declarative_base, Session

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is NOT set!")

# Railway provides mysql://...; ensure SQLAlchemy uses pymysql
if DATABASE_URL.startswith("mysql://"):
    DATABASE_URL = DATABASE_URL.replace("mysql://", "mysql+pymysql://", 1)

JWT_SECRET = os.getenv("JWT_SECRET_KEY", "uams-vercel-secret-2026")
JWT_ALGO = "HS256"

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# =====================================================================
# SQLAlchemy Models
# =====================================================================
class Department(Base):
    __tablename__ = "departments"
    department_id = Column(BigInteger, primary_key=True, autoincrement=True)
    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)

class DepartmentSpecialization(Base):
    __tablename__ = "department_specializations"
    specialization_id = Column(BigInteger, primary_key=True, autoincrement=True)
    department_id = Column(BigInteger, ForeignKey("departments.department_id"), nullable=False)
    track_cluster = Column(String(120), nullable=False)
    code = Column(String(30), unique=True, nullable=False)
    name = Column(String(160), nullable=False)
    focus_areas = Column(Text, nullable=False)
    intake_capacity = Column(Integer, default=60)
    is_active = Column(Boolean, default=True)

class Employee(Base):
    __tablename__ = "employees"
    employee_id = Column(BigInteger, primary_key=True, autoincrement=True)
    employee_code = Column(String(40), unique=True, nullable=False)
    full_name = Column(String(200), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    mobile = Column(String(20), nullable=False)
    department_code = Column(String(20), ForeignKey("departments.code"), nullable=False)
    specialization_code = Column(String(30), nullable=True)
    designation = Column(String(120), nullable=False)
    role_code = Column(String(50), nullable=False)
    basic_salary = Column(Numeric(12, 2), default=0.00)
    date_of_joining = Column(Date, nullable=False)
    status = Column(String(20), default="ACTIVE")
    created_at = Column(TIMESTAMP, server_default=func.now())

class UserCredential(Base):
    __tablename__ = "user_credentials"
    user_id = Column(BigInteger, primary_key=True, autoincrement=True)
    employee_id = Column(BigInteger, ForeignKey("employees.employee_id", ondelete="CASCADE"), unique=True, nullable=False)
    username = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    temp_password_plain = Column(String(100), nullable=True)
    role_code = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True)
    last_login_at = Column(DateTime, nullable=True)

class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    employee_code = Column(String(32), nullable=False)
    full_name = Column(String(120), nullable=False)
    department_code = Column(String(20), nullable=False)
    leave_type = Column(String(40), nullable=False)
    from_date = Column(Date, nullable=False)
    to_date = Column(Date, nullable=False)
    reason = Column(String(255), nullable=False)
    status = Column(Enum("PENDING", "APPROVED", "REJECTED"), default="PENDING")
    reviewed_by = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

# =====================================================================
# FastAPI App
# =====================================================================
app = FastAPI(title="University AMS — Live MySQL API (250 Tables)", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def generate_temp_password(length: int = 10) -> str:
    chars = string.ascii_letters + string.digits + "@#$"
    return "".join(secrets.choice(chars) for _ in range(length))

# =====================================================================
# Pydantic Schemas
# =====================================================================
class LoginRequest(BaseModel):
    username: str
    password: str

class EnrollRequest(BaseModel):
    full_name: str
    email: EmailStr
    mobile: str
    department_code: str
    specialization_code: Optional[str] = None
    designation: str
    role_code: str
    basic_salary: float = 65000.0
    date_of_joining: date = date.today()

class LeaveApplyPayload(BaseModel):
    employee_code: str
    full_name: str
    department_code: str
    leave_type: str
    from_date: date
    to_date: date
    reason: str

class LeaveStatusPayload(BaseModel):
    status: str  # "APPROVED" or "REJECTED"
    reviewed_by: Optional[str] = "HOD/HR"

# =====================================================================
# Endpoints
# =====================================================================
@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    dept_count = db.query(Department).count()
    return {"status": "ok", "db": "connected", "departments": dept_count}

@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    cred = db.query(UserCredential).filter(
        UserCredential.username == payload.username.strip(),
        UserCredential.is_active == True,
    ).first()
    if not cred or not pwd_context.verify(payload.password, cred.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    cred.last_login_at = datetime.now(timezone.utc)
    db.commit()

    emp = db.query(Employee).filter(Employee.employee_id == cred.employee_id).first()
    token = jwt.encode(
        {
            "sub": cred.username,
            "role": cred.role_code,
            "emp_code": emp.employee_code if emp else None,
            "exp": datetime.now(timezone.utc) + timedelta(hours=8),
        },
        JWT_SECRET,
        algorithm=JWT_ALGO,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "username": cred.username,
        "role_code": cred.role_code,
        "full_name": emp.full_name if emp else cred.username,
        "department_code": emp.department_code if emp else None,
        "designation": emp.designation if emp else None,
    }

@app.post("/api/employees/enroll", status_code=201)
def enroll_employee(payload: EnrollRequest, db: Session = Depends(get_db)):
    if db.query(Employee).filter(Employee.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already enrolled")

    dept = db.query(Department).filter(Department.code == payload.department_code.upper()).first()
    if not dept:
        raise HTTPException(status_code=400, detail=f"Department '{payload.department_code}' not found")

    next_num = db.query(Employee).count() + 101
    emp_code = f"UAMS-{dept.code}-{next_num}"
    username = f"{payload.full_name.lower().replace(' ', '.')}.{next_num}"
    temp_password = generate_temp_password(10)

    emp = Employee(
        employee_code=emp_code,
        full_name=payload.full_name,
        email=payload.email,
        mobile=payload.mobile,
        department_code=dept.code,
        specialization_code=payload.specialization_code,
        designation=payload.designation,
        role_code=payload.role_code.upper(),
        basic_salary=payload.basic_salary,
        date_of_joining=payload.date_of_joining,
    )
    db.add(emp)
    db.flush()

    cred = UserCredential(
        employee_id=emp.employee_id,
        username=username,
        password_hash=pwd_context.hash(temp_password),
        temp_password_plain=temp_password,
        role_code=emp.role_code,
    )
    db.add(cred)
    db.commit()

    return {
        "message": "Employee enrolled in MySQL and login credentials generated.",
        "employee_code": emp_code,
        "credentials": {"username": username, "temporary_password": temp_password},
    }

@app.get("/api/employees")
def list_employees(department_code: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Employee)
    if department_code:
        q = q.filter(Employee.department_code == department_code.upper())
    rows = q.all()
    return {
        "total": len(rows),
        "employees": [
            {
                "employee_id": r.employee_id,
                "employee_code": r.employee_code,
                "full_name": r.full_name,
                "department_code": r.department_code,
                "designation": r.designation,
                "role_code": r.role_code,
                "basic_salary": float(r.basic_salary),
                "status": r.status,
            }
            for r in rows
        ],
    }

@app.get("/api/departments")
def list_departments(db: Session = Depends(get_db)):
    depts = db.query(Department).filter(Department.is_active == True).all()
    return {
        "departments": [
            {"code": d.code, "name": d.name, "description": d.description}
            for d in depts
        ]
    }

@app.post("/api/leaves/apply")
def apply_leave(payload: LeaveApplyPayload, db: Session = Depends(get_db)):
    if payload.to_date < payload.from_date:
        raise HTTPException(status_code=400, detail="to_date cannot be earlier than from_date.")

    req = LeaveRequest(
        employee_code=payload.employee_code.strip(),
        full_name=payload.full_name.strip(),
        department_code=payload.department_code.strip().upper(),
        leave_type=payload.leave_type.strip(),
        from_date=payload.from_date,
        to_date=payload.to_date,
        reason=payload.reason.strip(),
        status="PENDING",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return {"message": "Leave request submitted.", "id": req.id, "status": req.status}

@app.get("/api/leaves")
def list_leaves(
    department_code: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(LeaveRequest)
    if department_code:
        query = query.filter(LeaveRequest.department_code == department_code.upper())
    if status:
        query = query.filter(LeaveRequest.status == status.upper())

    rows = query.order_by(LeaveRequest.id.desc()).all()
    return {
        "leaves": [
            {
                "id": r.id,
                "employee_code": r.employee_code,
                "full_name": r.full_name,
                "department_code": r.department_code,
                "leave_type": r.leave_type,
                "from_date": str(r.from_date),
                "to_date": str(r.to_date),
                "reason": r.reason,
                "status": r.status,
                "reviewed_by": r.reviewed_by,
            }
            for r in rows
        ]
    }

@app.patch("/api/leaves/{leave_id}/status")
def update_leave_status(
    leave_id: int,
    payload: LeaveStatusPayload,
    db: Session = Depends(get_db),
):
    new_status = payload.status.strip().upper()
    if new_status not in {"APPROVED", "REJECTED"}:
        raise HTTPException(status_code=400, detail="Status must be APPROVED or REJECTED.")

    req = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Leave request not found.")

    req.status = new_status
    req.reviewed_by = (payload.reviewed_by or "HOD/HR").strip()
    db.commit()
    return {"message": f"Leave #{leave_id} {new_status.lower()}.", "status": req.status}