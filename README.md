# Personal Finance Assistant

A local, offline financial decision support system and interactive chatbot built using Python and Streamlit. This application helps users track monthly budgets, model debt payoff strategies, compute SIP growth projections, manage expenses, and project savings goals through data-driven calculations and dynamic visualizations.

---

## Key Features

* Interactive Natural Language Processing Interface: Rule-based intent recognition engine for parsing financial queries, income declarations, and goal parameters without external API dependencies.
* 50/30/20 Budget Engine: Automated monthly budget allocation according to standard financial planning models (50%% Needs, 30%% Wants, 20%% Savings).
* Debt Payoff Analyzer: Deterministic simulations comparing Avalanche (highest interest rate first) and Snowball (lowest balance first) debt payoff strategies.
* Financial Projection Tools: Systematic Investment Plan (SIP) future value calculator, compound interest modeling, and goal timeline estimations.
* Dynamic Data Visualizations: Interactive Plotly-based charts for budget breakdown, expense tracking, debt reduction trajectories, and target progress.
* Automated Unit Testing Suite: Comprehensive unit testing framework covering engine mechanics, intent parsing, and chart rendering integrity.

---

## Project Structure

```
CHATBOT/
│
├── tests/
│   ├── __init__.py
│   ├── test_chatbot.py         # Unit tests for NLP engine and response generation
│   ├── test_debt_engine.py      # Unit tests for debt simulation algorithms
│   └── test_visualizations.py  # Unit tests for Plotly chart generators
│
├── app.py                      # Main Streamlit web application user interface
├── chatbot.py                  # Core NLP engine, intent matching, and response logic
├── constants.py                # Application configuration constants and parameters
├── db.py                       # Local state persistence and data storage interface
├── debt_engine.py              # Mathematical modeling for debt repayment strategies
├── visualizations.py           # Plotly visualization generation functions
└── requirements.txt            # Python package dependencies
```

---

## Technical Stack

* Language: Python 3.11+
* User Interface: Streamlit
* Data Visualization: Plotly
* Data Handling: Pandas, NumPy
* Testing Framework: Pytest

---

## Installation and Setup

### 1. Prerequisites

Ensure Python 3.11 or higher is installed on your system.

### 2. Environment Setup

Clone or place the repository in your working directory and open a terminal in the root folder:

```cmd
cd CHATBOT
```

It is recommended to use a virtual environment:

```cmd
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

Install required libraries using requirements.txt:

```cmd
pip install -r requirements.txt
```

---

## Running the Application

To launch the Streamlit web application:

```cmd
streamlit run app.py
```

Upon execution, the local server will start and open automatically in your browser at http://localhost:8501.

---

## Running Automated Tests

The project includes an automated test suite with 124 unit tests covering core utility functions, math engines, and visualization modules.

To run the complete test suite:

```cmd
python -m pytest
```

To view verbose execution details for each test case:

```cmd
python -m pytest -v
```

---

## Project Modules Description

* app.py: Handles user input, state management across user interactions, and page rendering layout.
* chatbot.py: Extracts numerical entities, routes intent categories, and outputs structured text responses.
* debt_engine.py: Calculates interest accruals, monthly payoff schedules, and timeline comparisons between debt management approaches.
* visualizations.py: Constructs plot traces and custom layouts for donut charts, bar plots, and line charts.
* db.py: Manages volatile and session-persistent local user financial data.
