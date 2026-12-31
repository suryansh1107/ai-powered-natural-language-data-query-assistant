
import logging
import re
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

MAX_FILE_SIZE_MB = 50
MAX_ROWS = 100_000
MAX_COLUMNS = 200

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def clean_column_names(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Clean and make column names unique."""

    dataframe = dataframe.copy()

    cleaned_names = []
    seen = {}

    for index, column in enumerate(dataframe.columns):

        name = str(column).strip()

        name = re.sub(r"\s+", "_", name)
        name = re.sub(r"[^a-zA-Z0-9_]", "", name)
        name = name.lower()

        if not name:
            name = f"column_{index + 1}"

        if name[0].isdigit():
            name = f"column_{name}"

        count = seen.get(name, 0)

        if count:
            unique_name = f"{name}_{count + 1}"
        else:
            unique_name = name

        seen[name] = count + 1
        cleaned_names.append(unique_name)

    dataframe.columns = cleaned_names

    return dataframe


def load_uploaded_file(uploaded_file) -> pd.DataFrame:
    """Read and validate uploaded CSV or Excel file."""

    if uploaded_file is None:
        raise ValueError("Please upload a file.")

    filename = uploaded_file.name
    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Only CSV, XLSX and XLS files are supported."
        )

    file_bytes = uploaded_file.getvalue()

    if not file_bytes:
        raise ValueError("Uploaded file is empty.")

    size_mb = len(file_bytes) / (1024 * 1024)

    if size_mb > MAX_FILE_SIZE_MB:
        raise ValueError(
            f"File size cannot exceed {MAX_FILE_SIZE_MB} MB."
        )

    try:
        uploaded_file.seek(0)

        if extension == ".csv":
            try:
                dataframe = pd.read_csv(
                    uploaded_file,
                    encoding="utf-8-sig",
                    low_memory=False
                )
            except UnicodeDecodeError:
                uploaded_file.seek(0)

                dataframe = pd.read_csv(
                    uploaded_file,
                    encoding="latin-1",
                    low_memory=False
                )

        elif extension == ".xlsx":
            dataframe = pd.read_excel(
                uploaded_file,
                engine="openpyxl"
            )

        else:
            dataframe = pd.read_excel(
                uploaded_file,
                engine="xlrd"
            )

    except Exception as exc:
        logger.exception("Uploaded file reading failed.")

        raise ValueError(
            "Unable to read this file. Check its format and contents."
        ) from exc

    if dataframe.empty:
        raise ValueError(
            "The uploaded file contains no data rows."
        )

    if len(dataframe) > MAX_ROWS:
        raise ValueError(
            f"Maximum supported rows: {MAX_ROWS:,}."
        )

    if len(dataframe.columns) > MAX_COLUMNS:
        raise ValueError(
            f"Maximum supported columns: {MAX_COLUMNS}."
        )

    dataframe = clean_column_names(dataframe)

    # Normalize unsupported or duplicate-looking data.
    dataframe = dataframe.convert_dtypes()

    logger.info(
        "File loaded successfully: %s rows, %s columns",
        len(dataframe),
        len(dataframe.columns)
    )

    return dataframe


def get_dataset_summary(dataframe: pd.DataFrame) -> dict:
    """Generate dataset overview and quality information."""

    if dataframe is None or dataframe.empty:
        raise ValueError("No dataset available.")

    return {
        "rows": len(dataframe),
        "columns": len(dataframe.columns),
        "missing_values": int(dataframe.isna().sum().sum()),
        "duplicate_rows": int(
            dataframe.duplicated().sum()
        ),
        "memory_usage_mb": round(
            dataframe.memory_usage(deep=True).sum()
            / (1024 * 1024),
            2
        ),
        "column_details": pd.DataFrame({
            "Column": dataframe.columns,
            "Data Type": [
                str(dtype) for dtype in dataframe.dtypes
            ],
            "Missing Values": [
                int(value)
                for value in dataframe.isna().sum()
            ],
            "Unique Values": [
                int(dataframe[column].nunique())
                for column in dataframe.columns
            ]
        })
    }
