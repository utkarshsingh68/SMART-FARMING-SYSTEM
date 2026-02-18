"""
Authentication API Endpoints
User registration, login, and token management
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from datetime import datetime, timedelta
import uuid
import logging

from app.core.database import get_database
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user
)
from app.core.config import settings
from app.models.user import (
    User, UserCreate, UserInDB, UserUpdate,
    Token, LoginRequest, PasswordChange, PasswordReset
)

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer()

# Demo user for when database is not connected
DEMO_USER = {
    "_id": "demo-user-001",
    "email": "admin@smartfarm.com",
    "username": "admin",
    "full_name": "Demo Admin",
    "role": "admin",
    "is_active": True,
    "hashed_password": get_password_hash("admin123"),
    "created_at": datetime.utcnow(),
}


@router.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, request: Request, db=Depends(get_database)):
    """Register a new user account"""
    # Check if in demo mode
    if not getattr(request.app.state, 'db_connected', False):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not available. Running in demo mode - use demo credentials to login."
        )
    
    # Check if email exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if username exists
    existing_username = await db.users.find_one({"username": user_data.username})
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create user
    user_dict = user_data.model_dump()
    user_dict["_id"] = str(uuid.uuid4())
    user_dict["hashed_password"] = get_password_hash(user_dict.pop("password"))
    user_dict["role"] = "farmer"
    user_dict["is_active"] = True
    user_dict["created_at"] = datetime.utcnow()
    user_dict["updated_at"] = None
    user_dict["last_login"] = None
    
    await db.users.insert_one(user_dict)
    
    logger.info(f"New user registered: {user_data.email}")
    
    return User(**user_dict)


@router.post("/login", response_model=Token)
async def login(login_data: LoginRequest, request: Request, db=Depends(get_database)):
    """Authenticate user and return tokens"""
    # Check if in demo mode (database not connected)
    if not getattr(request.app.state, 'db_connected', False):
        # Demo mode authentication
        if login_data.email == DEMO_USER["email"] and verify_password(login_data.password, DEMO_USER["hashed_password"]):
            user = DEMO_USER
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="In demo mode: use admin@smartfarm.com / admin123",
                headers={"WWW-Authenticate": "Bearer"}
            )
    else:
        # Normal database authentication
        user = await db.users.find_one({"email": login_data.email})
        
        if not user or not verify_password(login_data.password, user["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        if not user.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled"
            )
        
        # Update last login
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"last_login": datetime.utcnow()}}
        )
    
    # Generate tokens
    token_data = {"sub": user["_id"], "email": user["email"]}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    logger.info(f"User logged in: {login_data.email}")
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db=Depends(get_database)
):
    """Refresh access token using refresh token"""
    token = credentials.credentials
    token_data = decode_token(token)
    
    if not token_data or token_data.token_type != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Verify user still exists and is active
    user = await db.users.find_one({"_id": token_data.user_id})
    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Generate new tokens
    new_token_data = {"sub": user["_id"], "email": user["email"]}
    access_token = create_access_token(new_token_data)
    refresh_token = create_refresh_token(new_token_data)
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.get("/me", response_model=User)
async def get_current_user_info(current_user: UserInDB = Depends(get_current_user)):
    """Get current authenticated user information"""
    return User(**current_user.model_dump())


@router.put("/me", response_model=User)
async def update_current_user(
    user_update: UserUpdate,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Update current user profile"""
    update_data = user_update.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.utcnow()
    
    await db.users.update_one(
        {"_id": current_user.id},
        {"$set": update_data}
    )
    
    updated_user = await db.users.find_one({"_id": current_user.id})
    return User(**updated_user)


@router.post("/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: UserInDB = Depends(get_current_user),
    db=Depends(get_database)
):
    """Change user password"""
    if not verify_password(password_data.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
    
    new_hashed = get_password_hash(password_data.new_password)
    
    await db.users.update_one(
        {"_id": current_user.id},
        {"$set": {"hashed_password": new_hashed, "updated_at": datetime.utcnow()}}
    )
    
    return {"message": "Password changed successfully"}


@router.post("/logout")
async def logout(current_user: UserInDB = Depends(get_current_user)):
    """Logout user (client should discard tokens)"""
    # In a production system, you might want to blacklist the token
    # For now, we just return success and let the client handle token removal
    return {"message": "Logged out successfully"}
