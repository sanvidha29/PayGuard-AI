

from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional

from database import (
    initialize_database,
    get_recent_duplicate,
    save_transaction
)


app = FastAPI(
    title="PayGuard AI",
    description="AI-powered payment protection and recovery agent",
    version="0.3.0"
)


# Initialize SQLite database
initialize_database()


# Request models
class PaymentRequest(BaseModel):
    recipient: str
    amount: float
    intended_amount: Optional[float] = None


class TransactionRequest(BaseModel):
    recipient: str
    amount: float
    transaction_type: str = "UPI"


# Home route
@app.get("/")
def home():
    return {
        "message": "PayGuard AI backend is running",
        "status": "active"
    }


# Health check
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# Analyze payment risk
@app.post("/analyze-payment")
def analyze_payment(payment: PaymentRequest):

    risk_score = 0
    warnings = []

    # 1. Amount mismatch detection
    if payment.intended_amount is not None:

        if abs(payment.amount - payment.intended_amount) >= 0.01:

            risk_score += 40

            warnings.append({
                "type": "amount_mismatch",
                "message": (
                    f"You intended to pay Rs. {payment.intended_amount}, "
                    f"but the entered amount is Rs. {payment.amount}."
                )
            })

    # 2. Recent duplicate payment detection
    duplicate = get_recent_duplicate(
        payment.recipient,
        payment.amount,
        minutes=10
    )

    if duplicate:

        risk_score += 30

        warnings.append({
            "type": "possible_duplicate",
            "message": (
                f"A similar payment of Rs. {payment.amount} "
                f"to {payment.recipient} was recorded recently."
            ),
            "previous_transaction_id": duplicate["id"],
            "previous_transaction_time": duplicate["created_at"]
        })

    # 3. Calculate risk level
    if risk_score >= 60:

        risk_level = "HIGH"
        recommendation = "STOP_AND_VERIFY"

    elif risk_score >= 30:

        risk_level = "MEDIUM"
        recommendation = "RECHECK_PAYMENT"

    else:

        risk_level = "LOW"
        recommendation = "REVIEW_AND_PROCEED"

    # 4. Return analysis result
    return {
        "recipient": payment.recipient,
        "payment_amount": payment.amount,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "warnings": warnings,
        "recommendation": recommendation,
        "message": "Verify all payment details before authorization."
    }


# Save completed transaction
@app.post("/transactions")
def create_transaction(transaction: TransactionRequest):

    transaction_id = save_transaction(
        transaction.recipient,
        transaction.amount,
        transaction.transaction_type
    )

    return {
        "message": "Transaction saved successfully",
        "transaction_id": transaction_id,
        "recipient": transaction.recipient,
        "amount": transaction.amount,
        "transaction_type": transaction.transaction_type
    }
