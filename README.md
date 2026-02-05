# Chemical Equipment Parameter Visualizer

A hybrid Web and Desktop application for data visualization and analytics of chemical equipment.

## Tech Stack
- **Backend**: Python Django, Django REST Framework, Pandas (Data processing), ReportLab (PDF)
- **Web Frontend**: React.js, Chart.js, Axios
- **Desktop Frontend**: PyQt5, Matplotlib, Requests

## Features
- **CSV Upload**: Upload equipment data with columns: `Equipment Name, Type, Flowrate, Pressure, Temperature`.
- **Advanced Data Analytics**: 
    - Automatic calculation of total count, averages, and type distribution.
    - **Anomaly Detection**: Statistical Z-score calculation to identify critical equipment parameters.
    - **Correlation Analysis**: Pressure vs Temperature relationship mapping.
- **Visualization**: 
    - **Bar Charts**: Equipment type distribution.
    - **Scatter Plots**: Parameter correlation.
- **History Management**: Stores and displays the last 5 uploaded datasets.
- **PDF Reports**: Generate and download detailed PDF reports for any dataset.
- **Authentication**: Secured with Basic Authentication (Default: `admin` / `admin123`).

## How to Run

### 1. Backend (Django)
```bash
cd backend
python3 -m pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py runserver
```

### 2. Web Frontend (React)
```bash
cd frontend-web
npm install
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

### 3. Desktop Frontend (PyQt5)
```bash
cd frontend-desktop
python3 -m pip install -r requirements.txt
python3 desktop_app.py
```

## Sample Data
A sample CSV file `sample_equipment_data.csv` is provided in the root directory for testing.
