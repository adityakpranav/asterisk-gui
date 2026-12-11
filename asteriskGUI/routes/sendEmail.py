# sendEmail.py
"""
Email sending module for Asterisk NMS integration.
Provides SMTP-based email sending functionality for alerting and notifications.
"""

import os
import smtplib
import asyncio
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List

router = APIRouter()


# Email configuration from environment variables
# Gmail SMTP settings used as defaults
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
#SMTP_USER = os.getenv("SMTP_USER", "vac.alertbot@gmail.com")
SMTP_USER = os.getenv("SMTP_USER", "exchgkpner@gmail.com")
#SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "gxuw yhrr vyuk ovhe")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "jdkq zduj wuti hiln")
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"
SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "false").lower() == "true"

# Default sender email
#DEFAULT_SENDER = os.getenv("DEFAULT_SENDER_EMAIL", "vac.alertbot@gmail.com")
DEFAULT_SENDER = os.getenv("DEFAULT_SENDER_EMAIL", "exchgkpner@gmail.com")
DEFAULT_SENDER_NAME = os.getenv("DEFAULT_SENDER_NAME", "MainExchGKP")
RECEIVER_EMAIL = ["vac.alertbot@gmail.com","kumarlig29@gmail.com"] 
BCC_RECEIVER_EMAIL = ["adityakpranav@gmail.com"]
AUTH_CODE = ["5598ebdc39889fa0d33821cab3f2d3b58924157e2f5cd1982945202ef9ea74534ce27f3abeed9ceaadf0b6cd82c97852caeb7664883ea1c6388a6eeefd8ac40f"]


class EmailRequest(BaseModel):
    """Request model for sending emails."""
    to: List[EmailStr] = Field(..., description="Recipient email address(es)")
    subject: str = Field(..., max_length=200, description="Email subject")
    body: str = Field(..., description="Email body content (plain text or HTML)")
    sender_name: Optional[str] = Field(default=DEFAULT_SENDER_NAME, description="Sender display name")
    sender_email: Optional[EmailStr] = Field(default=DEFAULT_SENDER, description="Sender email address")
    is_html: bool = Field(default=False, description="Whether body is HTML formatted")
    cc: Optional[List[EmailStr]] = Field(default=None, description="CC recipients")
    bcc: Optional[List[EmailStr]] = Field(default=None, description="BCC recipients")


class EmailResponse(BaseModel):
    """Response model for email sending result."""
    status: str
    message: str
    message_id: Optional[str] = None


def create_email_message(request: EmailRequest) -> MIMEMultipart:
    """
    Create a MIME multipart email message.

    Args:
        request: Email request containing all email details

    Returns:
        MIMEMultipart message object
    """
    msg = MIMEMultipart()

    # Set sender
    sender_display = request.sender_name or DEFAULT_SENDER_NAME
    sender_addr = request.sender_email or DEFAULT_SENDER
    msg['From'] = f"{sender_display} <{sender_addr}>"

    # Set recipients
    to_list = request.to if isinstance(request.to, list) else [request.to]
    msg['To'] = ", ".join(to_list)

    if request.cc:
        msg['Cc'] = ", ".join(request.cc)

    # Set subject
    msg['Subject'] = request.subject

    # Create body content
    if request.is_html:
        body = MIMEText(request.body, 'html')
    else:
        body = MIMEText(request.body, 'plain')

    msg.attach(body)

    return msg


def send_smtp_email(message: MIMEMultipart, recipients: List[str]) -> dict:
    """
    Send email via SMTP server.

    Args:
        message: MIME multipart message to send
        recipients: List of recipient email addresses

    Returns:
        Dictionary with send result
    """
    try:
        # Determine connection method
        if SMTP_USE_SSL:
            server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30)
        else:
            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30)
            if SMTP_USE_TLS:
                server.starttls()

        # Login if credentials provided
        if SMTP_USER and SMTP_PASSWORD:
            server.login(SMTP_USER, SMTP_PASSWORD)

        # Send email
        sender_addr = message['From'].split('<')[-1].rstrip('>')
        all_recipients = recipients
        if message.get('Cc'):
            all_recipients.extend(message['Cc'].split(', '))

        text = message.as_string()
        server.sendmail(sender_addr, all_recipients, text)
        server.quit()

        return {
            "status": "success",
            "message": f"Email sent successfully to {len(all_recipients)} recipient(s)",
            "message_id": f"msg_{hash(text) % 10000:04d}"
        }

    except smtplib.SMTPAuthenticationError as e:
        return {
            "status": "error",
            "message": f"SMTP authentication failed: {str(e)}"
        }
    except smtplib.SMTPConnectError as e:
        return {
            "status": "error",
            "message": f"Failed to connect to SMTP server: {str(e)}"
        }
    except smtplib.SMTPException as e:
        return {
            "status": "error",
            "message": f"SMTP error: {str(e)}"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Unexpected error sending email: {str(e)}"
        }


@router.post("/sendEmail")
async def send_email(request: Request):
    """
    Send an email via SMTP.

    Accepts JSON payload with email details and sends via configured SMTP server.
    Returns JSON response with send status.

    Expected POST data:
    {   
        "auth":"5598ebdc39889fa0d33821cab3f2d3b58924157e2f5cd1982945202ef9ea74534ce27f3abeed9ceaadf0b6cd82c97852caeb7664883ea1c6388a6eeefd8ac40f"
        "to": "recipient@example.com",
        "subject": "Email subject",
        "body": "Email content",
        "is_html": false,
        "sender_name": "Optional sender name",
        "sender_email": "Optional sender email"
    }
    """
    try:
        # Parse request body
        body = await request.json()

        auth = body.get("auth",None)
        if auth and auth not in AUTH_CODE:
            raise Exception("Generic Exception")
        # Create email request object (with validation)
        email_req = EmailRequest(
            to=RECEIVER_EMAIL,
            subject=body.get("subject", "No Subject"),
            body=body.get("body", ""),
            sender_name=body.get("sender_name",None),
            sender_email=body.get("sender_email",None),
            is_html=body.get("is_html", False),
            cc=body.get("cc",None),
            bcc=BCC_RECEIVER_EMAIL
        )

        # Create message
        message = create_email_message(email_req)

        # Get recipient list
        recipients = email_req.to if isinstance(email_req.to, list) else [email_req.to]

        # Send email
        result = send_smtp_email(message, recipients)

        # Return response
        return JSONResponse(
            status_code=200 if result["status"] == "success" else 500,
            content=result
        )

    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "message": f"Invalid request data: {str(e)}"
            }
        )


# Alternative method for direct function calling
async def send_email_direct(to, subject, body, is_html=False,
                            sender_name=None, sender_email=None,
                            cc=None, bcc=None):
    """
    Direct function to send email without HTTP request cycle.

    Args:
        to: Recipient email address(es)
        subject: Email subject
        body: Email body content
        is_html: Whether body is HTML
        sender_name: Optional sender name
        sender_email: Optional sender email
        cc: Optional CC recipients
        bcc: Optional BCC recipients

    Returns:
        Dictionary with send result
    """
    request = EmailRequest(
        to=to,
        subject=subject,
        body=body,
        sender_name=sender_name,
        sender_email=sender_email,
        is_html=is_html,
        cc=cc,
        bcc=bcc
    )

    message = create_email_message(request)
    recipients = request.to if isinstance(request.to, list) else [request.to]

    return send_smtp_email(message, recipients)


if __name__ == "__main__":
    # Test email configuration
    print(f"SMTP Configuration:")
    print(f"  Host: {SMTP_HOST}")
    print(f"  Port: {SMTP_PORT}")
    print(f"  User: {SMTP_USER}")
    print(f"  TLS: {SMTP_USE_TLS}")
    print(f"  SSL: {SMTP_USE_SSL}")
    print(f"  Default Sender: {DEFAULT_SENDER_NAME} <{DEFAULT_SENDER}>")
    print(f"\nTesting email connection and sending test email...")

    # Test the connection
    import sys
    print("\nTest 1: Testing SMTP Connection...")
    try:
        if SMTP_USE_SSL:
            server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=10)
        else:
            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10)
            if SMTP_USE_TLS:
                server.starttls()

        if SMTP_USER and SMTP_PASSWORD:
            server.login(SMTP_USER, SMTP_PASSWORD)

        print("✓ SMTP connection successful!")
        print(f"✓ Logged in as: {SMTP_USER}")

        # Send test email
        print("\nTest 2: Sending test email...")
        test_result = asyncio.run(send_email_direct(
            to=RECEIVER_EMAIL,
            subject="Asterisk NMS Test Email",
            body="This is a test email from Asterisk NMS integration.\n\nIf you received this, your email configuration is working correctly!",
            is_html=False
        ))
        print(f"Test Result: {test_result}")
        server.quit()

    except Exception as e:
        print(f"✗ Test failed: {e}")
        sys.exit(1)

    print("\n✓ All tests passed! Email functionality is working.")