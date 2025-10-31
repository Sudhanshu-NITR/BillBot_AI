import os
import json
import requests
from dotenv import load_dotenv
from langchain.tools import tool
from pydantic import BaseModel, Field, ValidationError, model_validator
from typing import Optional

load_dotenv()

class CurrencyInput(BaseModel):
    amount: float
    from_currency: str

@tool("convert_currency")
def convert_currency(tool_input: str) -> str:
    """
    Convert a given amount from a source currency to INR (Indian Rupees).
    The input to this tool MUST be a single-line JSON string with keys "amount" and "from_currency".
    """
    try:
        input_data = json.loads(tool_input)
        validated_input = CurrencyInput(**input_data)
        amount = validated_input.amount
        from_currency = validated_input.from_currency
    except (json.JSONDecodeError, ValidationError) as e:
        return f"Error: Invalid input format. Details: {e}"
    to_currency = "INR"
    if from_currency.upper() == to_currency:
        return json.dumps({"converted_amount": amount, "currency": to_currency})
    api_key = os.getenv("CURRENCY_API_KEY")
    if not api_key:
        return "Error: Currency API key not found."
    try:
        response = requests.get(
            f"https://api.currencyapi.com/v3/latest?apikey={api_key}&base_currency={from_currency}&currencies={to_currency}"
        )
        response.raise_for_status()
        data = response.json()
        if "data" in data and to_currency in data["data"]:
            rate = data["data"][to_currency]["value"]
            converted_amount = round(amount * rate, 2)
            return json.dumps({"converted_amount": converted_amount, "currency": to_currency, "rate": rate})
        return f"Error: Could not find conversion rate in response. Response: {data}"
    except Exception as e:
        return f"Error during currency conversion: {e}"

class FolderSetupInput(BaseModel):
    folder_name: str = Field(description="The desired name for the new Google Drive folder.")

@tool("setup_google_drive_folder")
def setup_google_drive_folder(tool_input: str) -> str:
    """
    Creates a new folder in Google Drive and makes it shareable so the user can add files.
    The input MUST be a single-line JSON string with the key 'folder_name'.
    """
    try:
        input_data = json.loads(tool_input)
        validated_input = FolderSetupInput(**input_data)
        folder_name = validated_input.folder_name
        from agents.drive_agent import DriveAgent
        drive_agent = DriveAgent()
        folder_metadata = {'title': folder_name, 'mimeType': 'application/vnd.google-apps.folder'}
        folder = drive_agent.drive.CreateFile(folder_metadata)
        folder.Upload()
        folder.InsertPermission({'type': 'anyone', 'role': 'writer'})
        folder_link = folder['alternateLink']
        return json.dumps({"status": "success", "folder_name": folder_name, "folder_link": folder_link})
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Failed to create folder. Details: {str(e)}"})

class ProcessInvoicesInput(BaseModel):
    folder_link: Optional[str] = Field(default=None, description="The full Google Drive folder link.")
    folder_id: Optional[str] = Field(default=None, description="The ID of the Google Drive folder.")

    @model_validator(mode='before')
    def check_at_least_one_field(cls, values):
        if not values.get('folder_link') and not values.get('folder_id'):
            raise ValueError('Either "folder_link" or "folder_id" must be provided.')
        return values

@tool("get_invoice_texts_from_drive")
def get_invoice_texts_from_drive(tool_input: str) -> str:
    """
    Downloads all files from a Google Drive folder and extracts the raw text. Provide either 'folder_link' or 'folder_id'.
    """
    from agents.orchestrator import Orchestrator
    try:
        input_data = json.loads(tool_input)
        validated_input = ProcessInvoicesInput(**input_data)
        link_to_process = validated_input.folder_link or validated_input.folder_id
        if not link_to_process:
             return json.dumps({"status": "error", "message": "Could not determine a valid folder link or ID."})
        orchestrator = Orchestrator()
        file_texts = orchestrator.get_raw_text_from_drive_files(link_to_process)
        return json.dumps(file_texts)
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Error getting file texts: {str(e)}"})

class CreateExcelInput(BaseModel):
    invoice_data: list = Field(description="A list of JSON objects, where each object is the structured data from a single invoice.")

@tool("create_excel_report_from_data")
def create_excel_report_from_data(tool_input: str) -> str:
    """
    Takes a list of extracted invoice data (JSON) and creates an Excel report. Returns the file path.
    """
    from agents.orchestrator import Orchestrator
    try:
        input_data = json.loads(tool_input)
        validated_input = CreateExcelInput(**input_data)
        orchestrator = Orchestrator()
        file_path = orchestrator.create_excel_report(validated_input.invoice_data)
        if not file_path:
            return json.dumps({"status": "error", "message": "Excel report generation failed."})
        return json.dumps({"status": "success", "file_path": file_path})
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Error creating Excel report: {str(e)}"})

class FileUploadInput(BaseModel):
    # These names are now simpler and match what the agent naturally uses.
    file_path: str = Field(description="The local path of the file on the server to be uploaded.")
    folder_link: str = Field(description="The Google Drive link of the folder to upload the file to.")


@tool("upload_file_to_google_drive")
def upload_file_to_google_drive(tool_input: str) -> str:
    """
    Uploads a locally stored file (like an Excel report) to a specified Google Drive folder.
    Use this tool when the user asks you to upload a generated report.
    """
    try:
        input_data = json.loads(tool_input)
        # This validation will now pass with the agent's natural input
        validated_input = FileUploadInput(**input_data)
        file_path = validated_input.file_path
        folder_link = validated_input.folder_link

        from agents.drive_agent import DriveAgent
        drive_agent = DriveAgent()

        folder_id = drive_agent.extract_folderid_from_link(folder_link)
        if not folder_id:
            return json.dumps({"status": "error", "message": "Invalid destination folder link."})

        if not os.path.exists(file_path):
             return json.dumps({"status": "error", "message": f"File not found at local path: {file_path}"})

        file_metadata = {
            'title': os.path.basename(file_path),
            'parents': [{'id': folder_id}]
        }
        drive_file = drive_agent.drive.CreateFile(file_metadata)
        drive_file.SetContentFile(file_path)
        drive_file.Upload()

        return json.dumps({
            "status": "success",
            "message": f"Successfully uploaded {os.path.basename(file_path)}."
        })

    except Exception as e:
        return json.dumps({"status": "error", "message": f"File upload failed: {e}"})