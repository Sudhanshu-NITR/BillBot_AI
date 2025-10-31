import os
from agents.drive_agent import DriveAgent
from agents.parser_agent import ParserAgent
from agents.excel_agent import ExcelAgent

class Orchestrator:
    """
    The orchestrator class that manages file workflows.
    It does not contain any LLM logic itself.
    """
    def __init__(self):
        print("Orchestrator initializing file-handling specialist agents...")
        try:
            self.drive_agent = DriveAgent()
            self.parser_agent = ParserAgent()
            self.excel_agent = ExcelAgent()
            print("File-handling agents initialized successfully")
        except Exception as e:
            print(f"Critical Error during agent initialization. Error: {e}")
            raise
        
    def get_raw_text_from_drive_files(self, folder_link):
        print(f"\nStarting file download and parsing for folder: {folder_link}")
        drive_files = self.drive_agent.list_files_in_folder(folder_link=folder_link)
        if not drive_files:
            print("No files in the Drive folder.")
            return []
        
        all_file_texts = []
        downloaded_file_paths = []
        
        for file_obj in drive_files:
            file_title = file_obj['title']
            downloaded_path = self.drive_agent.download_file(file_obj=file_obj)
            if not downloaded_path:
                continue
            
            downloaded_file_paths.append(downloaded_path)
            raw_text = self.parser_agent.parse_file(downloaded_path)
            if not raw_text:
                continue
            
            all_file_texts.append({"file_name": file_title, "raw_text": raw_text})
        self._cleanup_temp_files(downloaded_file_paths)
        return all_file_texts

    def create_excel_report(self, all_extracted_data):
        print(f"\nFinalizing Process... Creating Excel report.")
        final_excel_path = self.excel_agent.create_excel_from_data(all_extracted_data)
        if final_excel_path:
            print(f"\n🎉 Workflow complete! Final report is available at: {final_excel_path}")
        else:
            print("\nWorkflow finished, but failed to generate the final Excel report.")
        return final_excel_path
    
    def _cleanup_temp_files(self, file_paths):
        print(f"Cleaning up {len(file_paths)} temporary invoice file(s)...")
        for path in file_paths:
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError as e:
                print(f"Error deleting temporary file {path}: {e}")