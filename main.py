from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from database import engine, Base, SessionLocal
import models, schemas
from datetime import datetime, timedelta
from jose import jwt, JWTError
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from auth import hash_password, verify_password


app = FastAPI(title="Yamuna Nagari API")

Base.metadata.create_all(bind=engine)

SECRET_KEY = "yamuna-nagari-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# ---------- DATABASE SESSION ----------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------- JWT CONFIG ----------

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    return user






# ---------- ROOT ----------

@app.get("/")
def root():
    return {"message": "Yamuna Nagari backend running"}

# ---------- LEAD APIs ----------

@app.post("/leads", response_model=schemas.LeadResponse)
def create_lead(lead: schemas.LeadCreate, db: Session = Depends(get_db)):
    new_lead = models.Lead(**lead.dict())
    db.add(new_lead)
    db.commit()
    db.refresh(new_lead)
    return new_lead

@app.get("/leads", response_model=list[schemas.LeadResponse])
def get_leads(db: Session = Depends(get_db)):
    return db.query(models.Lead).all()

# ---------- PLOT APIs ----------

@app.post("/plots", response_model=schemas.PlotResponse)
def create_plot(plot: schemas.PlotCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    new_plot = models.Plot(**plot.dict())
    db.add(new_plot)

    try:
        db.commit()
        db.refresh(new_plot)
        return new_plot

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Plot number already exists"
        )


@app.get("/plots", response_model=list[schemas.PlotResponse])
def get_plots(db: Session = Depends(get_db)):
    return db.query(models.Plot).all()


# ---------- PLOT RATE APIs ----------

@app.post("/plots/{plot_id}/rate", response_model=schemas.PlotRateResponse)
def add_plot_rate(
    plot_id: int,
    rate_data: schemas.PlotRateCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # Check plot exists
    plot = db.query(models.Plot).filter(models.Plot.id == plot_id).first()
    if not plot:
        raise HTTPException(status_code=404, detail="Plot not found")

    # Close existing active rate
    active_rate = (
        db.query(models.PlotRate)
        .filter(
            models.PlotRate.plot_id == plot_id,
            models.PlotRate.valid_to == None
        )
        .first()
    )

    if active_rate:
        active_rate.valid_to = rate_data.valid_from

    # Add new rate
    new_rate = models.PlotRate(
        plot_id=plot_id,
        rate_per_sqft=rate_data.rate_per_sqft,
        valid_from=rate_data.valid_from
    )

    db.add(new_rate)
    db.commit()
    db.refresh(new_rate)

    return new_rate

@app.get("/plots/{plot_id}/current-rate", response_model=schemas.PlotRateResponse)
def get_current_rate(plot_id: int, db: Session = Depends(get_db)):
    rate = (
        db.query(models.PlotRate)
        .filter(
            models.PlotRate.plot_id == plot_id,
            models.PlotRate.valid_to == None
        )
        .first()
    )

    if not rate:
        raise HTTPException(status_code=404, detail="No active rate found")

    return rate

@app.get("/plots/{plot_id}/rates", response_model=list[schemas.PlotRateResponse])
def get_rate_history(plot_id: int, db: Session = Depends(get_db)):
    rates = (
        db.query(models.PlotRate)
        .filter(models.PlotRate.plot_id == plot_id)
        .order_by(models.PlotRate.valid_from)
        .all()
    )

    return rates

@app.get("/plots/{plot_id}/price", response_model=schemas.PlotPriceResponse)
def get_plot_price(plot_id: int, db: Session = Depends(get_db)):
    # Get plot
    plot = db.query(models.Plot).filter(models.Plot.id == plot_id).first()
    if not plot:
        raise HTTPException(status_code=404, detail="Plot not found")

    # Get active rate
    rate = (
        db.query(models.PlotRate)
        .filter(
            models.PlotRate.plot_id == plot_id,
            models.PlotRate.valid_to == None
        )
        .first()
    )

    if not rate:
        raise HTTPException(status_code=404, detail="No active rate found")

    total_price = float(plot.area_sqft) * rate.rate_per_sqft

    return {
        "plot_number": plot.plot_number,
        "area_sqft": float(plot.area_sqft),
        "rate_per_sqft": rate.rate_per_sqft,
        "total_price": total_price
    }


# ---------- ADMIN USER APIs ----------
@app.post("/admin/create")
def create_admin(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(models.User).filter(models.User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Admin already exists")

    new_user = models.User(
        email=user.email,
        hashed_password=hash_password(user.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "Admin created successfully"}





def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


@app.post("/login", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    user = db.query(models.User).filter(
        models.User.email == form_data.username
    ).first()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }



