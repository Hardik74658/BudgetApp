from fastapi import FastAPI, APIRouter, HTTPException, Depends, Body, Path, Query, Request
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Literal, Dict, Any, cast
from datetime import datetime, timedelta, timezone
import os
import logging
import uuid
import bcrypt
from jose import jwt, JWTError
import httpx
from starlette.responses import RedirectResponse
import urllib.parse
import secrets

# --- Setup & Env ---
ROOT_DIR = os.path.dirname(__file__)
load_dotenv(os.path.join(ROOT_DIR, ".env"))

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get("DB_NAME", "pulsebudget_db")]  # default name if not set

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "45"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.environ.get("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

app = FastAPI(title="PulseBudget API")
api = APIRouter(prefix="/api")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# --- Helpers ---

def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode(), hashed.encode())
    except Exception:
        return False


def create_token(subject: str, token_type: Literal["access", "refresh"]) -> str:
    expire = now_utc() + (timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES) if token_type == "access" else timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
    payload = {"sub": subject, "type": token_type, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    credentials_error = HTTPException(status_code=401, detail={"errorCode": "UNAUTHORIZED", "message": "Invalid or expired token"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            raise credentials_error
        uid = payload.get("sub")
    except JWTError:
        raise credentials_error
    user = await db.users.find_one({"id": uid}, {"_id": 0})
    if not user:
        raise credentials_error
    return user


def decorate_transaction_for_viewer(raw: Dict[str, Any], viewer_id: str) -> Dict[str, Any]:
    data: Dict[str, Any] = {**raw}
    owes_list = data.get("owes") or []
    role: Literal["owner", "participant"] = "owner" if data.get("user_id") == viewer_id else "participant"
    viewer_amount: Optional[float] = None
    viewer_status: Optional[str] = None

    if owes_list:
        if role == "participant":
            share = next((oe for oe in owes_list if oe.get("user_id") == viewer_id), None)
            if share:
                viewer_amount = float(share.get("amount", 0) or 0)
                viewer_status = share.get("status")
            else:
                viewer_status = "settled"
        else:
            total = sum(float(oe.get("amount", 0) or 0) for oe in owes_list)
            open_amount = sum(float(oe.get("amount", 0) or 0) for oe in owes_list if oe.get("status") == "open")
            viewer_amount = total if total else None
            if viewer_amount is not None:
                if open_amount == 0:
                    viewer_status = "settled"
                elif open_amount == viewer_amount:
                    viewer_status = "open"
                else:
                    viewer_status = "mixed"

    data["viewer_role"] = role
    data["viewer_share_amount"] = viewer_amount
    data["viewer_share_status"] = viewer_status

    for key in ("date", "created_at"):
        if isinstance(data.get(key), str):
            data[key] = datetime.fromisoformat(data[key])

    return data

# --- Models ---

class ErrorModel(BaseModel):
    errorCode: str
    message: str
    details: Optional[Dict[str, Any]] = None


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    name: Optional[str] = None
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserPublic
    tokens: TokenPair


AccountType = Literal["cash", "bank", "wallet"]


class AccountCreate(BaseModel):
    name: str
    type: AccountType
    currency: str = "INR"
    opening_balance: float = 0.0


class Account(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    name: str
    type: AccountType
    currency: str
    balance: float
    created_at: datetime


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[AccountType] = None
    currency: Optional[str] = None
    balance: Optional[float] = None


class CategoryCreate(BaseModel):
    name: str
    icon: Optional[str] = None
    color: Optional[str] = None


class Category(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    name: str
    icon: Optional[str] = None
    color: Optional[str] = None
    created_at: datetime


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None


TxType = Literal["expense", "income", "transfer"]


class OweEntry(BaseModel):
    user_id: str
    amount: float
    status: Literal["open", "settled"] = "open"


class TransactionCreate(BaseModel):
    title: str
    amount: float
    currency: str = "INR"
    type: TxType
    from_account_id: str
    to_account_id: Optional[str] = None
    category_id: Optional[str] = None
    date: datetime = Field(default_factory=now_utc)
    note: Optional[str] = None
    owes: Optional[List[OweEntry]] = None


class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    title: str
    amount: float
    currency: str
    type: TxType
    from_account_id: str
    to_account_id: Optional[str] = None
    category_id: Optional[str] = None
    date: datetime
    note: Optional[str] = None
    owes: Optional[List[OweEntry]] = None
    settled: bool = False
    created_at: datetime
    viewer_role: Literal["owner", "participant"] = "owner"
    viewer_share_amount: Optional[float] = None
    viewer_share_status: Optional[Literal["open", "settled", "mixed"]] = None


class TransactionUpdate(BaseModel):
    title: Optional[str] = None
    note: Optional[str] = None
    category_id: Optional[str] = None


class DashboardResp(BaseModel):
    total_balance: float
    owed_to_you: float
    you_owe: float
    last5: List[Transaction]


# New: IOU Request models
class IOURequestCreate(BaseModel):
    target_email: EmailStr
    title: str
    amount: float
    currency: str = "INR"
    from_account_id: str
    category_id: Optional[str] = None
    date: datetime = Field(default_factory=now_utc)
    note: Optional[str] = None


class IOURequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    requester_id: str
    target_id: str
    title: str
    amount: float
    currency: str
    from_account_id: str
    category_id: Optional[str] = None
    date: datetime
    note: Optional[str] = None
    status: Literal["pending", "accepted", "declined"]
    transaction_id: Optional[str] = None
    created_at: datetime


# Edit request models (for tx involving peers)
class EditRequestCreate(BaseModel):
    title: Optional[str] = None
    note: Optional[str] = None
    category_id: Optional[str] = None


class EditRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    transaction_id: str
    requester_id: str
    target_id: str
    proposed: Dict[str, Any]
    status: Literal["pending", "accepted", "declined"]
    created_at: datetime


# --- Utility DB Functions ---

async def ensure_seed_data():
    meta = await db.meta.find_one({"key": "seeded"})
    if meta:
        return
    # users
    demo_id = str(uuid.uuid4())
    alice_id = str(uuid.uuid4())
    bob_id = str(uuid.uuid4())
    await db.users.insert_many([
        {"id": demo_id, "email": "demo@pulsebudget.dev", "hashed_password": hash_password("demo12345"), "name": "Demo User", "created_at": now_utc().isoformat()},
        {"id": alice_id, "email": "alice@example.com", "hashed_password": hash_password("password"), "name": "Alice", "created_at": now_utc().isoformat()},
        {"id": bob_id, "email": "bob@example.com", "hashed_password": hash_password("password"), "name": "Bob", "created_at": now_utc().isoformat()},
    ])
    # categories
    cat_ids = {n: str(uuid.uuid4()) for n in ["Food", "Transport", "Bills", "Entertainment", "Rent"]}
    await db.categories.insert_many([
        {"id": cid, "user_id": demo_id, "name": name, "icon": "", "color": "", "created_at": now_utc().isoformat()} for name, cid in cat_ids.items()
    ])
    # accounts (INR)
    cash_id = str(uuid.uuid4())
    bank_id = str(uuid.uuid4())
    wallet_id = str(uuid.uuid4())
    await db.accounts.insert_many([
        {"id": cash_id, "user_id": demo_id, "name": "Cash", "type": "cash", "currency": "INR", "balance": 2000.0, "created_at": now_utc().isoformat()},
        {"id": bank_id, "user_id": demo_id, "name": "Bank", "type": "bank", "currency": "INR", "balance": 15000.0, "created_at": now_utc().isoformat()},
        {"id": wallet_id, "user_id": demo_id, "name": "Wallet", "type": "wallet", "currency": "INR", "balance": 1200.0, "created_at": now_utc().isoformat()},
    ])
    # transactions samples
    t1_id = str(uuid.uuid4())
    t2_id = str(uuid.uuid4())
    t3_id = str(uuid.uuid4())
    await db.transactions.insert_many([
        {"id": t1_id, "user_id": demo_id, "title": "Groceries", "amount": 452.5, "currency": "INR", "type": "expense", "from_account_id": cash_id, "to_account_id": None, "category_id": cat_ids["Food"], "date": now_utc().isoformat(), "note": "Market", "owes": [{"user_id": alice_id, "amount": 226.25, "status": "open"}], "settled": False, "created_at": now_utc().isoformat()},
        {"id": t2_id, "user_id": demo_id, "title": "Salary", "amount": 25000.0, "currency": "INR", "type": "income", "from_account_id": bank_id, "to_account_id": None, "category_id": None, "date": now_utc().isoformat(), "note": None, "owes": None, "settled": True, "created_at": now_utc().isoformat()},
        {"id": t3_id, "user_id": alice_id, "title": "Dinner", "amount": 1200.0, "currency": "INR", "type": "expense", "from_account_id": None, "to_account_id": None, "category_id": None, "date": now_utc().isoformat(), "note": None, "owes": [{"user_id": demo_id, "amount": 400.0, "status": "open"}], "settled": False, "created_at": now_utc().isoformat()},
    ])
    # Adjust balances for demo user's accounts according to sample tx affecting their accounts
    await db.accounts.update_one({"id": cash_id}, {"$inc": {"balance": -452.5}})
    await db.accounts.update_one({"id": bank_id}, {"$inc": {"balance": +25000.0}})

    await db.meta.insert_one({"key": "seeded", "at": now_utc().isoformat(), "value": True})


@app.on_event("startup")
async def on_startup():
    await ensure_seed_data()


# --- Core Routes ---

@api.get("/", tags=["health"])
async def root():
    return {"message": "PulseBudget API is running"}


# Auth
class LoginReq(BaseModel):
    email: EmailStr
    password: str


@api.post("/auth/signup", response_model=AuthResponse, responses={400: {"model": ErrorModel}})
async def signup(payload: UserCreate):
    existing = await db.users.find_one({"email": payload.email})
    if existing:
        raise HTTPException(status_code=400, detail={"errorCode": "EMAIL_TAKEN", "message": "Email already registered"})
    uid = str(uuid.uuid4())
    user_doc = {
        "id": uid,
        "email": payload.email,
        "hashed_password": hash_password(payload.password),
        "name": payload.name or payload.email.split("@")[0],
        "created_at": now_utc().isoformat(),
    }
    await db.users.insert_one(user_doc)
    # Seed default categories for new user
    defaults = ["Food", "Transport", "Bills", "Entertainment", "Rent"]
    for name in defaults:
        await db.categories.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "name": name,
            "icon": "",
            "color": "",
            "created_at": now_utc().isoformat(),
        })
    tokens = TokenPair(access_token=create_token(uid, "access"), refresh_token=create_token(uid, "refresh"))
    return AuthResponse(user=UserPublic(id=uid, email=payload.email, name=user_doc["name"], created_at=datetime.fromisoformat(user_doc["created_at"])), tokens=tokens)


@api.post("/auth/login", response_model=AuthResponse, responses={400: {"model": ErrorModel}})
async def login(payload: LoginReq):
    user = await db.users.find_one({"email": payload.email})
    if not user or not verify_password(payload.password, user.get("hashed_password", "")):
        raise HTTPException(status_code=400, detail={"errorCode": "INVALID_CREDENTIALS", "message": "Email or password is incorrect"})
    uid = user["id"]
    tokens = TokenPair(access_token=create_token(uid, "access"), refresh_token=create_token(uid, "refresh"))
    return AuthResponse(user=UserPublic(id=uid, email=user["email"], name=user.get("name"), created_at=datetime.fromisoformat(user["created_at"])) , tokens=tokens)


class RefreshReq(BaseModel):
    refresh_token: str


@api.post("/auth/refresh", response_model=TokenPair, responses={401: {"model": ErrorModel}})
async def refresh_token(payload: RefreshReq):
    try:
        decoded = jwt.decode(payload.refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        if decoded.get("type") != "refresh":
            raise JWTError("wrong type")
        uid = decoded.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail={"errorCode": "INVALID_REFRESH", "message": "Refresh token invalid"})
    return TokenPair(access_token=create_token(str(uid), "access"), refresh_token=create_token(str(uid), "refresh"))


@api.get("/auth/me", response_model=UserPublic)
async def me(user=Depends(get_current_user)):
    return UserPublic(id=user["id"], email=user["email"], name=user.get("name"), created_at=datetime.fromisoformat(user["created_at"]))


@api.get("/auth/google", responses={501: {"model": ErrorModel}})
async def google_oauth_start():
    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    redirect_frontend = os.environ.get("OAUTH_REDIRECT_FRONTEND")
    redirect_uri = os.environ.get("OAUTH_REDIRECT_URI") or f"{os.environ.get('BACKEND_BASE_URL','http://localhost:8000')}/api/auth/google/callback"
    if not client_id:
        raise HTTPException(status_code=501, detail={"errorCode": "OAUTH_NOT_CONFIGURED", "message": "Google OAuth not configured. Set GOOGLE_CLIENT_ID & GOOGLE_CLIENT_SECRET in .env."})

    state = secrets.token_urlsafe(16)
    # store state in a very simple way - a real app should persist or use a signed state
    # we'll include redirect_frontend in state parameters so callback can redirect
    params = {
        "client_id": client_id,
        "response_type": "code",
        "scope": "openid email profile",
        "redirect_uri": redirect_uri,
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
    }
    auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urllib.parse.urlencode(params)}"
    # redirect user agent to Google
    return RedirectResponse(auth_url)


@api.get("/auth/google/callback", responses={501: {"model": ErrorModel}})
async def google_oauth_callback(request: Request):
    # Exchange code for tokens and sign-in the user
    # NOTE: This endpoint expects query params 'code' and 'state'
    q = request.query_params
    code = q.get("code")
    state = q.get("state")
    if not code:
        raise HTTPException(status_code=400, detail={"errorCode": "OAUTH_NO_CODE", "message": "Missing code from provider"})

    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.environ.get("OAUTH_REDIRECT_URI") or f"{os.environ.get('BACKEND_BASE_URL','http://localhost:8000')}/api/auth/google/callback"
    frontend_redirect = os.environ.get("OAUTH_REDIRECT_FRONTEND") or os.environ.get("FRONTEND_BASE_URL") or "http://localhost:3000/auth/oauth-redirect"

    if not client_id or not client_secret:
        raise HTTPException(status_code=501, detail={"errorCode": "OAUTH_NOT_CONFIGURED", "message": "Google OAuth not configured. Set GOOGLE_CLIENT_ID & GOOGLE_CLIENT_SECRET."})

    token_url = "https://oauth2.googleapis.com/token"
    async with httpx.AsyncClient() as client:
        data = {
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
        tok_resp = await client.post(token_url, data=data, headers={"Accept": "application/json"}, timeout=10.0)
        if tok_resp.status_code != 200:
            raise HTTPException(status_code=400, detail={"errorCode": "TOKEN_EXCHANGE_FAILED", "message": "Failed to exchange code for token"})
        tok_json = tok_resp.json()
        access_token = tok_json.get("access_token")
        id_token = tok_json.get("id_token")

        # Get userinfo
        userinfo = None
        try:
            ui = await client.get("https://www.googleapis.com/oauth2/v3/userinfo", headers={"Authorization": f"Bearer {access_token}"}, timeout=10.0)
            if ui.status_code == 200:
                userinfo = ui.json()
        except Exception:
            userinfo = None

    if not userinfo:
        raise HTTPException(status_code=400, detail={"errorCode": "USERINFO_FAILED", "message": "Failed to fetch user info from provider"})

    email = userinfo.get("email")
    name = userinfo.get("name") or userinfo.get("given_name") or email.split("@")[0]
    google_sub = userinfo.get("sub")

    # find or create user
    user = await db.users.find_one({"email": email})
    if not user:
        uid = str(uuid.uuid4())
        # Create a random password hash for record (unused) - user signs in with Google
        random_pw = secrets.token_urlsafe(32)
        user_doc = {
            "id": uid,
            "email": email,
            "hashed_password": hash_password(random_pw),
            "name": name,
            "google_sub": google_sub,
            "created_at": now_utc().isoformat(),
        }
        await db.users.insert_one(user_doc)
        user = user_doc
    else:
        # ensure google_sub is stored
        if not user.get("google_sub") and google_sub:
            await db.users.update_one({"id": user["id"]}, {"$set": {"google_sub": google_sub}})

    # create tokens
    uid = user["id"]
    tokens = TokenPair(access_token=create_token(uid, "access"), refresh_token=create_token(uid, "refresh"))

    # Redirect back to frontend with tokens encoded in fragment (so not sent to server logs)
    frag = urllib.parse.urlencode({"access_token": tokens.access_token, "refresh_token": tokens.refresh_token, "token_type": "bearer"})
    redirect_to = f"{frontend_redirect}#{frag}"
    return RedirectResponse(redirect_to)


# Accounts
@api.get("/accounts", response_model=List[Account])
async def list_accounts(user=Depends(get_current_user)):
    items = await db.accounts.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for it in items:
        it["created_at"] = datetime.fromisoformat(it["created_at"]) if isinstance(it.get("created_at"), str) else it["created_at"]
    return items


@api.post("/accounts", response_model=Account)
async def create_account(payload: AccountCreate, user=Depends(get_current_user)):
    aid = str(uuid.uuid4())
    doc = {
        "id": aid,
        "user_id": user["id"],
        "name": payload.name,
        "type": payload.type,
        "currency": payload.currency,
        "balance": float(payload.opening_balance),
        "created_at": now_utc().isoformat(),
    }
    await db.accounts.insert_one(doc)
    doc["created_at"] = datetime.fromisoformat(doc["created_at"])  # for model
    return Account(**doc)


@api.patch("/accounts/{account_id}", response_model=Account)
async def update_account(account_id: str = Path(...), payload: AccountUpdate = Body(...), user=Depends(get_current_user)):
    update: Dict[str, Any] = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    acc = await db.accounts.find_one({"id": account_id, "user_id": user["id"]})
    if not acc:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Account not found"})
    if update:
        await db.accounts.update_one({"id": account_id}, {"$set": update})
    acc_fresh = await db.accounts.find_one({"id": account_id}, {"_id": 0})
    if not acc_fresh:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Account not found"})
    acc_fresh["created_at"] = datetime.fromisoformat(acc_fresh["created_at"]) if isinstance(acc_fresh.get("created_at"), str) else acc_fresh["created_at"]
    return Account(**acc_fresh)


# Categories
@api.get("/categories", response_model=List[Category])
async def list_categories(user=Depends(get_current_user)):
    cats = await db.categories.find({"user_id": user["id"]}, {"_id": 0}).sort("name", 1).to_list(1000)
    for c in cats:
        c["created_at"] = datetime.fromisoformat(c["created_at"]) if isinstance(c.get("created_at"), str) else c["created_at"]
    return cats


@api.post("/categories", response_model=Category)
async def create_category(payload: CategoryCreate, user=Depends(get_current_user)):
    cid = str(uuid.uuid4())
    doc = {
        "id": cid,
        "user_id": user["id"],
        "name": payload.name,
        "icon": payload.icon,
        "color": payload.color,
        "created_at": now_utc().isoformat(),
    }
    await db.categories.insert_one(doc)
    doc["created_at"] = datetime.fromisoformat(doc["created_at"])  # for model
    return Category(**doc)


@api.patch("/categories/{category_id}", response_model=Category)
async def update_category(category_id: str, payload: CategoryUpdate, user=Depends(get_current_user)):
    existing = await db.categories.find_one({"id": category_id, "user_id": user["id"]})
    if not existing:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Category not found"})
    update = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if update:
        await db.categories.update_one({"id": category_id}, {"$set": update})
    fresh = await db.categories.find_one({"id": category_id}, {"_id": 0})
    if not fresh:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Category not found"})
    fresh["created_at"] = datetime.fromisoformat(fresh["created_at"]) if isinstance(fresh.get("created_at"), str) else fresh["created_at"]
    return Category(**fresh)


@api.delete("/categories/{category_id}")
async def delete_category(category_id: str, user=Depends(get_current_user)):
    existing = await db.categories.find_one({"id": category_id, "user_id": user["id"]})
    if not existing:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Category not found"})
    await db.categories.delete_one({"id": category_id})
    return {"success": True}


# Transactions
@api.get("/transactions", response_model=List[Transaction])
async def list_transactions(
    user=Depends(get_current_user),
    account_id: Optional[str] = Query(None),
    category_id: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200)
):
    uid = user["id"]
    conditions: List[Dict[str, Any]] = [{"$or": [{"user_id": uid}, {"owes.user_id": uid}]}]

    if account_id:
        conditions.append({"$or": [{"from_account_id": account_id}, {"to_account_id": account_id}]})
    if category_id:
        conditions.append({"category_id": category_id})
    if q:
        conditions.append({"title": {"$regex": q, "$options": "i"}})
    if start_date or end_date:
        date_filter: Dict[str, Any] = {}
        if start_date:
            date_filter["$gte"] = start_date
        if end_date:
            date_filter["$lte"] = end_date
        conditions.append({"date": date_filter})

    query: Dict[str, Any]
    if len(conditions) == 1:
        query = conditions[0]
    else:
        query = {"$and": conditions}

    docs = await db.transactions.find(query, {"_id": 0}).sort("date", -1).limit(limit).to_list(length=limit)
    hydrated = [decorate_transaction_for_viewer(doc, uid) for doc in docs]
    return hydrated


@api.post("/transactions", response_model=Transaction, responses={400: {"model": ErrorModel}})
async def create_transaction(payload: TransactionCreate, user=Depends(get_current_user)):
    # Validate accounts ownership
    from_acc = await db.accounts.find_one({"id": payload.from_account_id, "user_id": user["id"]}) if payload.from_account_id else None
    to_acc = await db.accounts.find_one({"id": payload.to_account_id, "user_id": user["id"]}) if payload.to_account_id else None

    if payload.type != "transfer" and not from_acc:
        raise HTTPException(status_code=400, detail={"errorCode": "ACCOUNT_INVALID", "message": "From account not found"})
    if payload.type == "transfer" and (not from_acc or not to_acc or from_acc["id"] == to_acc["id"]):
        raise HTTPException(status_code=400, detail={"errorCode": "TRANSFER_INVALID", "message": "Invalid transfer accounts"})

    tid = str(uuid.uuid4())
    doc = {
        "id": tid,
        "user_id": user["id"],
        "title": payload.title,
        "amount": float(payload.amount),
        "currency": payload.currency,
        "type": payload.type,
        "from_account_id": payload.from_account_id,
        "to_account_id": payload.to_account_id,
        "category_id": payload.category_id,
        "date": payload.date.isoformat() if isinstance(payload.date, datetime) else str(payload.date),
        "note": payload.note,
        "owes": [oe.model_dump() for oe in (payload.owes or [])],
        "settled": False if (payload.owes and len(payload.owes) > 0) else True,
        "created_at": now_utc().isoformat(),
    }

    # Adjust balances (best-effort atomic)
    if payload.type == "expense":
        assert from_acc is not None
        await db.accounts.update_one({"id": from_acc["id"]}, {"$inc": {"balance": -abs(payload.amount)}})
    elif payload.type == "income":
        assert from_acc is not None
        await db.accounts.update_one({"id": from_acc["id"]}, {"$inc": {"balance": abs(payload.amount)}})
    elif payload.type == "transfer":
        assert from_acc is not None and to_acc is not None
        await db.accounts.update_one({"id": from_acc["id"]}, {"$inc": {"balance": -abs(payload.amount)}})
        await db.accounts.update_one({"id": to_acc["id"]}, {"$inc": {"balance": abs(payload.amount)}})

    await db.transactions.insert_one(doc)
    decorated = decorate_transaction_for_viewer(doc, user["id"])
    return Transaction(**decorated)


@api.patch("/transactions/{transaction_id}", response_model=Transaction)
async def update_transaction(transaction_id: str, payload: TransactionUpdate, user=Depends(get_current_user)):
    tx = await db.transactions.find_one({"id": transaction_id, "user_id": user["id"]})
    if not tx:
        # Allow edit if participant with owes? We'll still restrict to owner for simplicity
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Transaction not found"})
    update = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if update:
        await db.transactions.update_one({"id": transaction_id}, {"$set": update})
    fresh = await db.transactions.find_one({"id": transaction_id}, {"_id": 0})
    if not fresh:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Transaction not found"})
    decorated = decorate_transaction_for_viewer(fresh, user["id"])
    return Transaction(**decorated)


# Owes & Settle
class SettleReq(BaseModel):
    transaction_id: str
    for_user_id: Optional[str] = None  # if None and user is owner, settle all


@api.get("/balances/peers")
async def peers_balance(user=Depends(get_current_user)):
    uid = user["id"]
    owed_to_you = 0.0
    you_owe = 0.0
    # you created tx -> others owe you
    cursor = db.transactions.find({"user_id": uid, "owes": {"$exists": True, "$ne": []}})
    async for tx in cursor:
        for oe in (tx.get("owes") or []):
            if oe.get("status") == "open":
                owed_to_you += float(oe.get("amount", 0))
    # others created tx where you appear in owes
    cursor2 = db.transactions.find({"owes": {"$exists": True, "$ne": []}, "owes.user_id": uid})
    async for tx in cursor2:
        for oe in (tx.get("owes") or []):
            if oe.get("user_id") == uid and oe.get("status") == "open":
                you_owe += float(oe.get("amount", 0))
    return {"owed_to_you": round(owed_to_you, 2), "you_owe": round(you_owe, 2)}


@api.post("/settle")
async def settle(payload: SettleReq, user=Depends(get_current_user)):
    tx = await db.transactions.find_one({"id": payload.transaction_id})
    if not tx:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Transaction not found"})
    uid = user["id"]
    owes_raw = cast(List[Dict[str, Any]], tx.get("owes") or [])
    owes: List[Dict[str, Any]] = [dict(oe) for oe in owes_raw]
    changed = False
    for oe in owes:
        if (tx["user_id"] == uid and (payload.for_user_id is None or oe.get("user_id") == payload.for_user_id)) or (oe.get("user_id") == uid):
            if oe.get("status") == "open":
                oe["status"] = "settled"
                changed = True
    if not changed:
        return {"updated": False}
    all_settled = all(oe.get("status") == "settled" for oe in owes) if owes else True
    await db.transactions.update_one({"id": tx["id"]}, {"$set": {"owes": owes, "settled": all_settled}})
    return {"updated": True, "settled": all_settled}


# IOU Requests
@api.post("/requests", response_model=IOURequest)
async def create_iou_request(payload: IOURequestCreate, user=Depends(get_current_user)):
    target = await db.users.find_one({"email": payload.target_email})
    if not target:
        raise HTTPException(status_code=404, detail={"errorCode": "USER_NOT_FOUND", "message": "Target user not found"})
    from_acc = await db.accounts.find_one({"id": payload.from_account_id, "user_id": user["id"]})
    if not from_acc:
        raise HTTPException(status_code=400, detail={"errorCode": "ACCOUNT_INVALID", "message": "From account not found"})
    rid = str(uuid.uuid4())
    doc = {
        "id": rid,
        "requester_id": user["id"],
        "target_id": target["id"],
        "title": payload.title,
        "amount": float(payload.amount),
        "currency": payload.currency,
        "from_account_id": payload.from_account_id,
        "category_id": payload.category_id,
        "date": payload.date.isoformat(),
        "note": payload.note,
        "status": "pending",
        "transaction_id": None,
        "created_at": now_utc().isoformat(),
    }
    await db.iou_requests.insert_one(doc)
    for k in ["date", "created_at"]:
        doc[k] = datetime.fromisoformat(doc[k])
    return IOURequest(**doc)


class RequestsList(BaseModel):
    incoming: List[IOURequest]
    outgoing: List[IOURequest]
    edit_incoming: List[EditRequest]
    edit_outgoing: List[EditRequest]


@api.get("/requests", response_model=RequestsList)
async def list_requests(user=Depends(get_current_user)):
    uid = user["id"]
    in_docs = await db.iou_requests.find({"target_id": uid}, {"_id": 0}).sort("created_at", -1).to_list(100)
    out_docs = await db.iou_requests.find({"requester_id": uid}, {"_id": 0}).sort("created_at", -1).to_list(100)
    for col in (in_docs, out_docs):
        for d in col:
            for k in ["date", "created_at"]:
                if isinstance(d.get(k), str):
                    d[k] = datetime.fromisoformat(d[k])
    # edit requests
    ein = await db.edit_requests.find({"target_id": uid}, {"_id": 0}).sort("created_at", -1).to_list(100)
    eout = await db.edit_requests.find({"requester_id": uid}, {"_id": 0}).sort("created_at", -1).to_list(100)
    for col in (ein, eout):
        for d in col:
            if isinstance(d.get("created_at"), str):
                d["created_at"] = datetime.fromisoformat(d["created_at"])
    return RequestsList(incoming=[IOURequest(**d) for d in in_docs], outgoing=[IOURequest(**d) for d in out_docs], edit_incoming=[EditRequest(**d) for d in ein], edit_outgoing=[EditRequest(**d) for d in eout])


@api.post("/requests/{request_id}/accept")
async def accept_request(request_id: str, user=Depends(get_current_user)):
    req = await db.iou_requests.find_one({"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Request not found"})
    if req["target_id"] != user["id"]:
        raise HTTPException(status_code=403, detail={"errorCode": "FORBIDDEN", "message": "Only target can accept"})
    if req.get("status") != "pending":
        return {"ok": True, "status": req.get("status")}

    # Create transaction for requester with owes entry listing target user
    requester = await db.users.find_one({"id": req["requester_id"]})
    if not requester:
        raise HTTPException(status_code=400, detail={"errorCode": "USER_INVALID", "message": "Requester missing"})
    from_acc = await db.accounts.find_one({"id": req["from_account_id"], "user_id": req["requester_id"]})
    if not from_acc:
        raise HTTPException(status_code=400, detail={"errorCode": "ACCOUNT_INVALID", "message": "From account not found for requester"})

    tx = {
        "id": str(uuid.uuid4()),
        "user_id": req["requester_id"],
        "title": req["title"],
        "amount": float(req["amount"]),
        "currency": req["currency"],
        "type": "expense",
        "from_account_id": req["from_account_id"],
        "to_account_id": None,
        "category_id": req.get("category_id"),
        "date": req["date"],
        "note": req.get("note"),
        "owes": [{"user_id": req["target_id"], "amount": float(req["amount"]), "status": "settled"}],
        "settled": True,
        "created_at": now_utc().isoformat(),
    }
    await db.accounts.update_one({"id": from_acc["id"]}, {"$inc": {"balance": -abs(float(req["amount"]))}})
    await db.transactions.insert_one(tx)
    await db.iou_requests.update_one({"id": request_id}, {"$set": {"status": "accepted", "transaction_id": tx["id"]}})
    return {"ok": True, "transaction_id": tx["id"]}


@api.post("/requests/{request_id}/decline")
async def decline_request(request_id: str, user=Depends(get_current_user)):
    req = await db.iou_requests.find_one({"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Request not found"})
    if req["target_id"] != user["id"]:
        raise HTTPException(status_code=403, detail={"errorCode": "FORBIDDEN", "message": "Only target can decline"})
    await db.iou_requests.update_one({"id": request_id}, {"$set": {"status": "declined"}})
    return {"ok": True}


# Edit requests for transactions with peers
@api.post("/transactions/{transaction_id}/edit-request")
async def request_edit_transaction(transaction_id: str, payload: EditRequestCreate, user=Depends(get_current_user)):
    tx = await db.transactions.find_one({"id": transaction_id})
    if not tx:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Transaction not found"})
    # If no peers involved, allow direct edit using PATCH
    if not tx.get("owes"):
        raise HTTPException(status_code=400, detail={"errorCode": "NO_PEERS", "message": "Transaction has no peers; edit directly."})
    uid = user["id"]
    # Determine target: if requester is owner, send to first owe user; else send to owner
    if uid == tx["user_id"]:
        target_id = tx["owes"][0]["user_id"]
    else:
        target_id = tx["user_id"]
    er = {
        "id": str(uuid.uuid4()),
        "transaction_id": transaction_id,
        "requester_id": uid,
        "target_id": target_id,
        "proposed": {k: v for k, v in payload.model_dump(exclude_none=True).items()},
        "status": "pending",
        "created_at": now_utc().isoformat(),
    }
    await db.edit_requests.insert_one(er)
    er["created_at"] = datetime.fromisoformat(er["created_at"])
    return EditRequest(**er)


@api.post("/edit-requests/{edit_id}/accept")
async def accept_edit_request(edit_id: str, user=Depends(get_current_user)):
    er = await db.edit_requests.find_one({"id": edit_id})
    if not er:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Edit request not found"})
    if er["target_id"] != user["id"]:
        raise HTTPException(status_code=403, detail={"errorCode": "FORBIDDEN", "message": "Only target can accept"})
    await db.transactions.update_one({"id": er["transaction_id"]}, {"$set": er["proposed"]})
    await db.edit_requests.update_one({"id": edit_id}, {"$set": {"status": "accepted"}})
    return {"ok": True}


@api.post("/edit-requests/{edit_id}/decline")
async def decline_edit_request(edit_id: str, user=Depends(get_current_user)):
    er = await db.edit_requests.find_one({"id": edit_id})
    if not er:
        raise HTTPException(status_code=404, detail={"errorCode": "NOT_FOUND", "message": "Edit request not found"})
    if er["target_id"] != user["id"]:
        raise HTTPException(status_code=403, detail={"errorCode": "FORBIDDEN", "message": "Only target can decline"})
    await db.edit_requests.update_one({"id": edit_id}, {"$set": {"status": "declined"}})
    return {"ok": True}


# Dashboard
@api.get("/dashboard", response_model=DashboardResp)
async def dashboard(user=Depends(get_current_user)):
    uid = user["id"]
    accounts = await db.accounts.find({"user_id": uid}, {"_id": 0}).to_list(1000)
    total_balance = sum(float(a.get("balance", 0)) for a in accounts)
    pb = await peers_balance(user)
    last5_docs = await db.transactions.find({"$or": [{"user_id": uid}, {"owes.user_id": uid}]}, {"_id": 0}).sort("date", -1).limit(5).to_list(5)
    decorated_last5 = [decorate_transaction_for_viewer(doc, uid) for doc in last5_docs]
    last5 = [Transaction(**t) for t in decorated_last5]
    return DashboardResp(total_balance=round(total_balance, 2), owed_to_you=pb["owed_to_you"], you_owe=pb["you_owe"], last5=last5)


# Include router and CORS
app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
