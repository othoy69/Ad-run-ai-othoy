"""
Google Sheets Connector for MetaAdsAI
Handles read/write operations to Google Sheets for reporting.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from googleapiclient import errors
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from src.config import get_config
from src.utils.logging_system import get_api_logger

logger = get_api_logger()


@dataclass
class SheetData:
    """Data to be written to a sheet."""
    range_name: str
    values: List[List[Any]]


class GoogleSheetsConnector:
    """Google Sheets API connector."""

    SCOPES = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]

    def __init__(self, credentials_file: Optional[str] = None, spreadsheet_id: Optional[str] = None):
        config = get_config()
        self.credentials_file = credentials_file or config.google_sheets.credentials_file
        self.spreadsheet_id = spreadsheet_id or config.google_sheets.spreadsheet_id
        self.service = None
        self.drive_service = None
        self._authenticate()

    def _authenticate(self):
        """Authenticate with Google Sheets API."""
        try:
            if Path(self.credentials_file).exists():
                credentials = service_account.Credentials.from_service_account_file(
                    self.credentials_file,
                    scopes=self.SCOPES
                )
            else:
                # Try environment variable or default path
                credentials = None
                logger.warning(f"Credentials file not found: {self.credentials_file}")

            if credentials:
                self.service = build('sheets', 'v4', credentials=credentials)
                self.drive_service = build('drive', 'v3', credentials=credentials)
                logger.info("Google Sheets authenticated successfully")
            else:
                logger.warning("Google Sheets authentication skipped - no credentials")

        except RefreshError as e:
            logger.error(f"Failed to refresh credentials: {e}")
            raise
        except Exception as e:
            logger.error(f"Google Sheets authentication failed: {e}")
            raise

    def _ensure_service(self):
        """Ensure the service is available."""
        if self.service is None:
            self._authenticate()
        if self.service is None:
            raise Exception("Google Sheets service not available")

    # ============ Spreadsheet Operations ============

    def get_spreadsheet(self) -> Dict:
        """Get spreadsheet metadata."""
        self._ensure_service()

        try:
            spreadsheet = self.service.spreadsheets().get(
                spreadsheetId=self.spreadsheet_id
            ).execute()

            logger.info(f"Retrieved spreadsheet: {spreadsheet.get('properties', {}).get('title')}")
            return spreadsheet

        except errors.HttpError as e:
            logger.error(f"Failed to get spreadsheet: {e}")
            raise

    def create_spreadsheet(
        self,
        title: str,
        folder_id: Optional[str] = None
    ) -> str:
        """Create a new spreadsheet."""
        self._ensure_service()

        spreadsheet_body = {
            'properties': {
                'title': title,
                'locale': 'en_US',
                'timeZone': 'Asia/Dhaka'
            }
        }

        try:
            spreadsheet = self.service.spreadsheets().create(
                body=spreadsheet_body,
                fields='spreadsheetId'
            ).execute()

            spreadsheet_id = spreadsheet.get('spreadsheetId')

            if folder_id and self.drive_service:
                # Move to folder
                file = self.drive_service.files().update(
                    fileId=spreadsheet_id,
                    addParents=[folder_id],
                    fields='id, parents'
                ).execute()

            logger.info(f"Created spreadsheet: {spreadsheet_id}")
            return spreadsheet_id

        except errors.HttpError as e:
            logger.error(f"Failed to create spreadsheet: {e}")
            raise

    # ============ Sheet Operations ============

    def get_sheet_info(self, spreadsheet_id: Optional[str] = None) -> Dict:
        """Get sheet properties."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        try:
            spreadsheet = self.service.spreadsheets().get(
                spreadsheetId=sid,
                fields='sheets.properties'
            ).execute()

            return spreadsheet.get('sheets', [])

        except errors.HttpError as e:
            logger.error(f"Failed to get sheet info: {e}")
            raise

    def create_sheet(
        self,
        title: str,
        row_count: int = 1000,
        column_count: int = 26,
        spreadsheet_id: Optional[str] = None
    ) -> bool:
        """Create a new sheet in the spreadsheet."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        requests = [{
            'addSheet': {
                'properties': {
                    'title': title,
                    'gridProperties': {
                        'rowCount': row_count,
                        'columnCount': column_count
                    }
                }
            }
        }]

        try:
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=sid,
                body={'requests': requests}
            ).execute()

            logger.info(f"Created sheet: {title}")
            return True

        except errors.HttpError as e:
            logger.error(f"Failed to create sheet: {e}")
            return False

    # ============ Read Operations ============

    def read_range(
        self,
        range_name: str,
        spreadsheet_id: Optional[str] = None
    ) -> List[List[Any]]:
        """Read a range of cells."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=sid,
                range=range_name
            ).execute()

            values = result.get('values', [])
            logger.info(f"Read {len(values)} rows from {range_name}")
            return values

        except errors.HttpError as e:
            logger.error(f"Failed to read range {range_name}: {e}")
            return []

    def read_all(self, spreadsheet_id: Optional[str] = None) -> Dict[str, List[List[Any]]]:
        """Read all sheets and their data."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        try:
            spreadsheet = self.service.spreadsheets().get(
                spreadsheetId=sid
            ).execute()

            all_data = {}
            for sheet in spreadsheet.get('sheets', []):
                sheet_title = sheet['properties']['title']
                data = self.read_range(f"{sheet_title}!A:Z", sid)
                all_data[sheet_title] = data

            return all_data

        except errors.HttpError as e:
            logger.error(f"Failed to read all sheets: {e}")
            return {}

    # ============ Write Operations ============

    def write_range(
        self,
        range_name: str,
        values: List[List[Any]],
        spreadsheet_id: Optional[str] = None,
        value_input_option: str = "RAW"
    ) -> bool:
        """Write values to a range."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        body = {
            'values': values
        }

        try:
            result = self.service.spreadsheets().values().update(
                spreadsheetId=sid,
                range=range_name,
                valueInputOption=value_input_option,
                body=body
            ).execute()

            logger.info(f"Wrote {result.get('updatedCells', 0)} cells to {range_name}")
            return True

        except errors.HttpError as e:
            logger.error(f"Failed to write to {range_name}: {e}")
            return False

    def append_rows(
        self,
        sheet_name: str,
        values: List[List[Any]],
        spreadsheet_id: Optional[str] = None
    ) -> bool:
        """Append rows to a sheet."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        range_name = f"{sheet_name}!A:A"

        body = {
            'values': values
        }

        try:
            result = self.service.spreadsheets().values().append(
                spreadsheetId=sid,
                range=range_name,
                valueInputOption="RAW",
                body=body
            ).execute()

            logger.info(f"Appended {len(values)} rows to {sheet_name}")
            return True

        except errors.HttpError as e:
            logger.error(f"Failed to append rows: {e}")
            return False

    def clear_range(
        self,
        range_name: str,
        spreadsheet_id: Optional[str] = None
    ) -> bool:
        """Clear a range of cells."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        try:
            self.service.spreadsheets().values().clear(
                spreadsheetId=sid,
                range=range_name
            ).execute()

            logger.info(f"Cleared range: {range_name}")
            return True

        except errors.HttpError as e:
            logger.error(f"Failed to clear range: {e}")
            return False

    # ============ Formatting ============

    def format_header(
        self,
        sheet_name: str,
        start_row: int = 1,
        end_row: int = 1,
        spreadsheet_id: Optional[str] = None
    ) -> bool:
        """Format the header row with bold text and background color."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        requests = [
            {
                'repeatCell': {
                    'range': {
                        'sheetId': sheet_name,
                        'startRowIndex': start_row - 1,
                        'endRowIndex': end_row
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'backgroundColor': {
                                'red': 0.2,
                                'green': 0.4,
                                'blue': 0.8
                            },
                            'textFormat': {
                                'bold': True,
                                'foregroundColor': {
                                    'red': 1,
                                    'green': 1,
                                    'blue': 1
                                }
                            }
                        }
                    },
                    'fields': 'userEnteredFormat'
                }
            },
            {
                'freeze': {
                    'rows': 1
                }
            }
        ]

        try:
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=sid,
                body={'requests': requests}
            ).execute()

            logger.info(f"Formatted header in {sheet_name}")
            return True

        except errors.HttpError as e:
            logger.error(f"Failed to format header: {e}")
            return False

    def set_column_widths(
        self,
        sheet_name: str,
        column_widths: Dict[str, int],  # e.g., {"A": 200, "B": 100}
        spreadsheet_id: Optional[str] = None
    ) -> bool:
        """Set column widths."""
        self._ensure_service()
        sid = spreadsheet_id or self.spreadsheet_id

        requests = []
        for column, width in column_widths.items():
            requests.append({
                'updateDimensionProperties': {
                    'range': {
                        'sheetId': sheet_name,
                        'dimension': 'COLUMNS',
                        'startIndex': ord(column) - ord('A'),
                        'endIndex': ord(column) - ord('A') + 1
                    },
                    'properties': {
                        'pixelSize': width
                    },
                    'fields': 'pixelSize'
                }
            })

        try:
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=sid,
                body={'requests': requests}
            ).execute()

            return True

        except errors.HttpError as e:
            logger.error(f"Failed to set column widths: {e}")
            return False

    # ============ Report Writing ============

    def write_daily_report(
        self,
        metrics: Dict[str, Any],
        date: Optional[str] = None
    ) -> bool:
        """Write a daily performance report."""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        sheet_name = f"Daily_{datetime.now().strftime('%Y%m')}"

        # Ensure sheet exists
        self.create_sheet(sheet_name)

        # Prepare header
        header = [
            "Date",
            "Campaign",
            "Platform",
            "Spend",
            "Impressions",
            "Reach",
            "Clicks",
            "CTR",
            "CPC",
            "CPM",
            "Conversations",
            "Cost/Conversation"
        ]

        # Check if header exists
        existing_data = self.read_range(f"{sheet_name}!A:A")
        if not existing_data:
            self.write_range(f"{sheet_name}!A1", [header])
            start_row = 2
        else:
            start_row = len(existing_data) + 1

        # Write metrics rows
        for campaign_name, data in metrics.items():
            row = [
                date,
                campaign_name,
                data.get('platform', 'Meta'),
                data.get('spend', 0),
                data.get('impressions', 0),
                data.get('reach', 0),
                data.get('clicks', 0),
                data.get('ctr', 0),
                data.get('cpc', 0),
                data.get('cpm', 0),
                data.get('conversations', 0),
                data.get('cost_per_conversation', 0)
            ]

            range_name = f"{sheet_name}!A{start_row}"
            self.write_range(range_name, [row])
            start_row += 1

        logger.info(f"Wrote daily report for {date}")
        return True

    def write_campaign_comparison(
        self,
        campaigns: List[Dict[str, Any]]
    ) -> bool:
        """Write campaign comparison data."""
        sheet_name = "Campaign_Comparison"

        # Ensure sheet exists
        self.create_sheet(sheet_name)

        header = [
            "Campaign ID",
            "Campaign Name",
            "Status",
            "Spend",
            "ROAS",
            "CTR",
            "CPC",
            "CPM",
            "Impressions",
            "Reach",
            "Frequency"
        ]

        rows = [header]
        for campaign in campaigns:
            rows.append([
                campaign.get('id', ''),
                campaign.get('name', ''),
                campaign.get('status', ''),
                campaign.get('spend', 0),
                campaign.get('roas', 0),
                campaign.get('ctr', 0),
                campaign.get('cpc', 0),
                campaign.get('cpm', 0),
                campaign.get('impressions', 0),
                campaign.get('reach', 0),
                campaign.get('frequency', 0)
            ])

        self.write_range(f"{sheet_name}!A1", rows)

        logger.info(f"Wrote {len(campaigns)} campaigns to comparison sheet")
        return True


# Singleton instance
_sheets_instance: Optional[GoogleSheetsConnector] = None


def get_sheets() -> Optional[GoogleSheetsConnector]:
    """Get or create Google Sheets singleton."""
    global _sheets_instance
    if _sheets_instance is None:
        config = get_config()
        if config.google_sheets.spreadsheet_id:
            _sheets_instance = GoogleSheetsConnector()
    return _sheets_instance
