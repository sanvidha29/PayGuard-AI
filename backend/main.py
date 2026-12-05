
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

from database import (
    initialize_database,
    get_recent_duplicate,
    save_transaction
)


app = FastAPI(
    title="PayGuard AI",
    description="AI-powered payment protection and online refund recovery agent",
    version="0.4.0"
)


# Allow React frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://payguard-ai.onrender.com"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Initialize database
initialize_database()


# -----------------------------
# REQUEST MODELS
# -----------------------------

class PaymentRequest(BaseModel):
    recipient: str
    amount: float = Field(gt=0)
    intended_amount: Optional[float] = Field(default=None, gt=0)


class TransactionRequest(BaseModel):
    recipient: str
    amount: float = Field(gt=0)
    transaction_type: str = "UPI"


class RefundRequest(BaseModel):
    customer_name: str
    shopping_platform: str
    order_id: str
    product_name: str
    refund_amount: float = Field(gt=0)
    return_date: str
    refund_status: str
    problem_description: str
    support_email: Optional[str] = None


# -----------------------------
# HOME AND HEALTH
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "PayGuard AI backend is running",
        "status": "active",
        "modules": [
            "Payment Protection",
            "ClaimBack AI Refund Recovery"
        ]
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# -----------------------------
# MODULE 1: PAYMENT PROTECTION
# -----------------------------

@app.post("/analyze-payment")
def analyze_payment(payment: PaymentRequest):

    risk_score = 0
    warnings = []

    # Amount mismatch detection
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

    # Possible duplicate payment detection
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

    # Determine risk level
    if risk_score >= 60:
        risk_level = "HIGH"
        recommendation = "STOP_AND_VERIFY"

    elif risk_score >= 30:
        risk_level = "MEDIUM"
        recommendation = "RECHECK_PAYMENT"

    else:
        risk_level = "LOW"
        recommendation = "REVIEW_AND_PROCEED"

    return {
        "recipient": payment.recipient,
        "payment_amount": payment.amount,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "warnings": warnings,
        "recommendation": recommendation,
        "message": "Verify all payment details before authorization."
    }


# Save a completed transaction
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


# -----------------------------
# MODULE 2: CLAIMBACK AI
# ONLINE REFUND RECOVERY
# -----------------------------

@app.post("/recover-refund")
def recover_refund(refund: RefundRequest):

    status = refund.refund_status.strip().lower()

    # Identify the reported refund situation
    if status in ["not received", "pending", "initiated", "delayed"]:

        case_status = "REFUND_PENDING"
        priority = "FOLLOW_UP_REQUIRED"

        next_steps = [
            "Check the return confirmation from the shopping platform.",
            "Verify the refund initiation date and expected refund timeline.",
            "Check the original payment method for the refund.",
            "Contact the platform's customer support if the stated refund timeline has passed.",
            "Keep the order ID and return confirmation as evidence."
        ]

    elif status in ["rejected", "failed", "cancelled"]:

        case_status = "REFUND_PROBLEM"
        priority = "ACTION_REQUIRED"

        next_steps = [
            "Check the reason given for refund rejection or failure.",
            "Collect the return confirmation and relevant order details.",
            "Contact the platform's customer support for clarification.",
            "Ask for a refund reference number or written explanation.",
            "Escalate through the appropriate grievance channel if unresolved."
        ]

    else:

        case_status = "STATUS_NEEDS_VERIFICATION"
        priority = "VERIFY_WITH_PLATFORM"

        next_steps = [
            "Check the latest refund status on the shopping platform.",
            "Verify the original payment method.",
            "Check your bank statement or payment account.",
            "Contact customer support if the refund cannot be confirmed."
        ]

    # Generate a complaint email draft
    subject = (
        f"Refund Follow-up Request - Order ID {refund.order_id}"
    )

    complaint_email = f"""
Dear {refund.shopping_platform} Support Team,

I am writing to request an update regarding the refund for my returned order.

Customer Name: {refund.customer_name}
Order ID: {refund.order_id}
Product: {refund.product_name}
Refund Amount: Rs. {refund.refund_amount:.2f}
Return Date: {refund.return_date}
Current Refund Status: {refund.refund_status}

Problem Description:
{refund.problem_description}

I request you to kindly investigate this matter and provide:

1. The current status of my refund.
2. The refund initiation date, if applicable.
3. The expected date of credit to my original payment method.
4. A refund reference number or transaction reference, if available.

Please review my request and provide an update at the earliest.

Thank you,
{refund.customer_name}
"""

    return {
        "agent": "ClaimBack AI",
        "case_status": case_status,
        "priority": priority,
        "order_details": {
            "platform": refund.shopping_platform,
            "order_id": refund.order_id,
            "product_name": refund.product_name,
            "refund_amount": refund.refund_amount,
            "return_date": refund.return_date,
            "refund_status": refund.refund_status
        },
        "problem_description": refund.problem_description,
        "recommended_actions": next_steps,
        "complaint_email": {
            "recipient": refund.support_email,
            "subject": subject,
            "body": complaint_email.strip()
        },
        "message": (
            "Refund investigation prepared. Review the details "
            "and complaint draft before contacting the platform."
        ),
        "requires_user_approval": True
    }


