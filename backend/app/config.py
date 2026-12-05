import os
from dotenv import load_dotenv

load_dotenv()
jwt_secret = os.getenv("JWT_SECRET", "dev-only-change-me-in-prod")
jwt_algo = "HS256"
jwt_expires = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

id_model = os.getenv("MODEL_ID", "eliya/forensics_0.3B_base_deepfake_classifier")
secondary_model = os.getenv("SECONDARY_MODEL_ID", "").strip()
ensemble_primary_weight = float(os.getenv("ENSEMBLE_PRIMARY_WEIGHT", "0.45"))
target_sr = int(os.getenv("TARGET_SR", "16000"))
chunk_dur = int(os.getenv("CHUNK_DURATION_S", "10"))
device = os.getenv("DEVICE", "auto")  # "cpu" | "cuda" | "auto"

midtrans_server_key = os.getenv("MIDTRANS_SERVER_KEY", "")
midtrans_is_production = os.getenv("MIDTRANS_IS_PRODUCTION", "false").lower() == "true"
