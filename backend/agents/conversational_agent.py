import os
import json
import re
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.memory import ConversationBufferMemory
from pydantic import BaseModel, Field
from typing import List

# Import your tools
from agents.tools import convert_currency, setup_google_drive_folder, get_invoice_texts_from_drive, create_excel_report_from_data, upload_file_to_google_drive

# 1. DEFINE THE STRUCTURED OUTPUT SCHEMA (THE INVOICE)
class Item(BaseModel):
    Description: str = Field(description="Description of the item or service.")
    Quantity: float = Field(description="The quantity of the item.")
    UnitPrice: float = Field(description="The price per unit of the item.")
    Amount: float = Field(description="The total amount for the line item.")

class InvoiceData(BaseModel):
    InvoiceNumber: str = Field(description="The invoice number.")
    InvoiceDate: str = Field(description="The date of the invoice in YYYY-MM-DD format.")
    VendorName: str = Field(description="The name of the vendor or company providing the goods/services.")
    CustomerName: str = Field(description="The name of the customer being billed.")
    GSTIN: str = Field(description="The GST Identification Number of the vendor, if present.")
    Subtotal: float = Field(description="The total amount before taxes.")
    Tax: float = Field(description="The total tax amount.")
    TotalAmount: float = Field(description="The final total amount due.")
    Currency: str = Field(description="The currency of the invoice amounts (e.g., 'INR', 'USD').")
    PaymentTerms: str = Field(description="The payment terms, such as 'Net 30 Days'.")
    ItemsList: List[Item] = Field(description="A list of all line items from the invoice.")
    TotalAmountINR: float = Field(description="The final total amount converted to INR. If the currency is already INR, this is the same as TotalAmount.")


class ConversationalAgent:
    def __init__(self, session_id):
        self.session_id = session_id
        self.state = {}
        
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            temperature=0.1,
            google_api_key=os.getenv("GOOGLE_API_KEY")
        )
        # --- Tools for the Conversational Agent ---
        self.tools = [
            convert_currency,
            setup_google_drive_folder,
            get_invoice_texts_from_drive,
            create_excel_report_from_data,
            upload_file_to_google_drive
        ]
        
        # --- 2. BUILD THE SPECIALIZED EXTRACTOR ---
        extraction_prompt = PromptTemplate.from_template(
            "Extract the structured data from this invoice text:\n\n{invoice_text}"
        )
        self.extraction_chain = extraction_prompt | self.llm.with_structured_output(InvoiceData)

        # --- Build the Conversational Agent ---
        prompt_template = self._create_conversational_prompt()
        self.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
        agent = create_react_agent(self.llm, self.tools, prompt_template)
        self.agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.memory,
            verbose=True, 
            handle_parsing_errors=True,
            max_iterations=15
        )
        print(f"Conversational Agent initialized for session {session_id}")

    def _create_conversational_prompt(self):
        # This prompt is now simpler, as it no longer needs the huge JSON schema.
        template = """
        You are BillBot, a helpful and friendly AI assistant for invoice processing and file management.
        Engage in a friendly conversation and help the user with their requests.
        
        You have access to the following tools:
        {tools}

        Use the following format for your thought process:

        Thought: The user is asking a question or giving a command. I need to decide if I can answer directly or if I need to use a tool.
        Action: The tool to use, chosen from [{tool_names}].
        Action Input: The input for the tool, as a single-line JSON string.
        Observation: The result from the tool.
        ... (this Thought/Action/Action Input/Observation can repeat N times) ...
        Thought: I now have enough information to respond to the user.
        Final Answer: The final, conversational response to the user.

        --- IMPORTANT RULES ---
        - If you don't know the answer or the request is out of scope, politely say so.
        - Your main goal is to be helpful and conversational.
        - Before using any tool, you MUST have all the required inputs for it. If you are missing information (like a folder_name), your ONLY job is to ask the user for it.
        - If a tool's input requires a list of objects, make sure the value in your JSON is a proper JSON array, NOT a stringified list.

        Begin!

        Previous conversation history:
        {chat_history}

        New user input: {input}

        {agent_scratchpad}
        """
        return PromptTemplate.from_template(template)

    def _run_data_extraction(self, raw_text: str) -> dict:
        """A dedicated, memory-less agent run for pure data extraction."""
        try:
            # 3. USE THE NEW, RELIABLE EXTRACTION CHAIN
            response_pydantic = self.extraction_chain.invoke({"invoice_text": raw_text})
            # Convert the Pydantic model back to a dictionary for the rest of the workflow
            response_dict = response_pydantic.dict()
            
            # If currency is not INR, use the convert_currency tool
            if response_dict.get('Currency') and response_dict['Currency'].upper() != 'INR':
                amount_to_convert = response_dict.get('TotalAmount', 0)
                currency_input = json.dumps({'amount': amount_to_convert, 'from_currency': response_dict['Currency']})
                conversion_result_str = convert_currency.run(currency_input)
                conversion_result = json.loads(conversion_result_str)
                response_dict['TotalAmountINR'] = conversion_result.get('converted_amount', response_dict['TotalAmount'])
            else:
                response_dict['TotalAmountINR'] = response_dict.get('TotalAmount')

            return response_dict
        except Exception as e:
            print(f"Extraction chain failed: {e}")
            return {"error": f"Extraction failed: {str(e)}"}

    def run(self, user_input: str) -> str:
        """The main run method that orchestrates the workflow."""
        
        # Intent Recognition: Check if the user wants to process files
        process_keywords = ['process', 'proceed', 'go ahead', 'run the invoices', 'start']
        if any(keyword in user_input.lower() for keyword in process_keywords):
            
            folder_link = None
            # 1. Try to find a link in the user's CURRENT message first
            drive_link_match = re.search(r"(https://drive\.google\.com/drive/folders/[\w-]+)", user_input)
            
            if drive_link_match:
                folder_link = drive_link_match.group(1)
                self.state['folder_link'] = folder_link # Save it to working memory
                print(f"Found and saved folder link from user input: {folder_link}")
            else:
                # 2. If no link in the message, check working memory from previous steps
                folder_link = self.state.get('folder_link')

            # 3. If there's still no link, ask the user for one
            if not folder_link:
                return "I don't have a folder link to process. Could you please provide one, or ask me to create one for you?"

            # Add user message and a friendly "starting" message to memory
            self.memory.chat_memory.add_user_message(user_input)
            self.memory.chat_memory.add_ai_message("Great, I'm starting the process now. This may take a moment...")
            
            # 4. Get raw texts using the found folder link
            tool_input = json.dumps({"folder_link": folder_link})
            file_texts_str = get_invoice_texts_from_drive.run(tool_input)
            all_file_texts = json.loads(file_texts_str)
            
            if not all_file_texts or isinstance(all_file_texts, dict) and "error" in all_file_texts:
                return "I couldn't find any processable files in that folder. Please ensure they are uploaded and are in PDF or image format."

            # 5. Loop through texts and extract data
            all_extracted_data = []
            for file_info in all_file_texts:
                print(f"Extracting data from: {file_info['file_name']}...")
                extracted_json = self._run_data_extraction(file_info['raw_text'])
                if "error" not in extracted_json:
                    extracted_json['SourceFile'] = file_info['file_name']
                    all_extracted_data.append(extracted_json)

            if not all_extracted_data:
                return "I was able to read the files, but I couldn't extract any valid invoice data from them."

            # 6. Create the Excel report
            tool_input = json.dumps({"invoice_data": all_extracted_data})
            report_result_str = create_excel_report_from_data.run(tool_input)
            report_result = json.loads(report_result_str)
            excel_path = report_result.get("file_path")
            
            self.state['excel_path'] = excel_path
            
            # 7. Add a summary to chat history and respond to user
            summary = f"I have successfully processed {len(all_extracted_data)} files and created the report. The file is saved at '{excel_path}' on the server."
            self.memory.chat_memory.add_ai_message(summary)
            return f"{summary} Would you like me to upload it to Google Drive for you?"
        
        # If not a 'process' command, run the general conversational agent
        else:
            response = self.agent_executor.invoke({"input": user_input})
            output = response.get("output", "I'm sorry, I encountered an error.")
            
            # Check if the agent created a folder, and if so, save the link to state
            drive_link_match = re.search(r"(https://drive\.google\.com/drive/folders/[\w-]+)", output)
            if drive_link_match:
                self.state['folder_link'] = drive_link_match.group(1)
                print(f"Saved folder link to state: {self.state['folder_link']}")

            return output