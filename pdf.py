# -*- coding: utf-8 -*-
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Preformatted, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.enums import TA_LEFT
from xml.sax.saxutils import escape

styles = getSampleStyleSheet()

title_style = ParagraphStyle('TitleX', parent=styles['Title'], fontSize=24, spaceAfter=6, textColor=colors.HexColor("#1a1a2e"))
subtitle_style = ParagraphStyle('SubtitleX', parent=styles['Normal'], fontSize=12, textColor=colors.HexColor("#555555"), spaceAfter=20)
section_style = ParagraphStyle('SectionX', parent=styles['Heading1'], fontSize=16, spaceBefore=22, spaceAfter=10,
                                textColor=colors.white, backColor=colors.HexColor("#2d3561"),
                                leftIndent=6, borderPadding=(6, 6, 6, 6))
item_num_style = ParagraphStyle('ItemNum', parent=styles['Normal'], fontSize=10.5, spaceBefore=14, spaceAfter=2,
                                 textColor=colors.HexColor("#2d3561"), fontName='Helvetica-Bold')
label_wrong = ParagraphStyle('LabelWrong', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor("#a4133c"),
                              fontName='Helvetica-Bold', spaceBefore=4, spaceAfter=2)
label_right = ParagraphStyle('LabelRight', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor("#2b7a0b"),
                              fontName='Helvetica-Bold', spaceBefore=4, spaceAfter=2)
label_ok = ParagraphStyle('LabelOK', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor("#2b7a0b"),
                           fontName='Helvetica-Bold', spaceBefore=4, spaceAfter=2)
code_wrong_style = ParagraphStyle('CodeWrong', parent=styles['Code'], fontSize=9, leading=12,
                                   backColor=colors.HexColor("#fdecea"), borderColor=colors.HexColor("#a4133c"),
                                   borderWidth=0.5, borderPadding=6, fontName='Courier')
code_right_style = ParagraphStyle('CodeRight', parent=styles['Code'], fontSize=9, leading=12,
                                   backColor=colors.HexColor("#eafaf1"), borderColor=colors.HexColor("#2b7a0b"),
                                   borderWidth=0.5, borderPadding=6, fontName='Courier')
explain_style = ParagraphStyle('Explain', parent=styles['Normal'], fontSize=9.5, leading=13, spaceBefore=4, spaceAfter=6,
                                textColor=colors.HexColor("#222222"))
toc_style = ParagraphStyle('TOC', parent=styles['Normal'], fontSize=11, spaceAfter=4)

def pre(text, style):
    return Preformatted(text, style)

def para(text, style):
    return Paragraph(text, style)

# ---------------------------------------------------------------------------
# DATA: each section is (title, [ (original_sql, corrected_sql_or_None, explanation, ok_flag) ])
# ok_flag True  -> query was already correct (shown as a single verified block)
# ok_flag False -> query had errors (shown as Original -> Corrected -> Explanation)
# ---------------------------------------------------------------------------

sections = []

# 1. SELECT & ORDER BY -------------------------------------------------------
sections.append(("1. Basic SELECT & ORDER BY", [
    ("SELECT * FROM Products\nORDER BY Price;", None,
     "Correct. Retrieves every column from <b>Products</b> and sorts the result set by <b>Price</b> in ascending order (the default).", True),
    ("SELECT * FROM PRODUCTS\nORDER BY PRICE", None,
     "Correct. Same query, ascending order is implied when ASC/DESC is omitted.", True),
    ("SELECT * FROM PRODUCTS\nORDER BY PRICE DESC", None,
     "Correct. The DESC keyword sorts from highest price to lowest.", True),
    ("SELECT * FROM CUSTOMER\nWHERE COUNTRY=INIDA\nORDER BY COUNTRY NAME ASC,COUNTRY DESC;",
     "SELECT * FROM CUSTOMERS\nWHERE COUNTRY='INDIA'\nORDER BY CUSTOMERNAME ASC, COUNTRY DESC;",
     "Errors fixed: (1) 'INIDA' is a misspelling of INDIA and, like all text values, must be wrapped in quotes — bare INDIA would be read as a column name. "
     "(2) 'COUNTRY NAME' is not a valid column (space not allowed); it should reference an existing column such as CUSTOMERNAME. "
     "(3) Table name changed to the plural CUSTOMERS to match the rest of the set. Sorting by the same column twice with conflicting directions is unusual — kept here only as an example of a multi-column ORDER BY.", False),
]))

# 2. WHERE, AND/OR/NOT --------------------------------------------------------
sections.append(("2. WHERE Clause, AND / OR / NOT", [
    ("SELECT * FROM CUSTOMERS\nWHERE COUNTRY='sPAIN' AND CUSTIOMERnAME LIKE 'G%'\nWHERE COUNTRY ='SPAIN' AND CUSTOMERNAME LIKE 'G%'",
     "SELECT * FROM CUSTOMERS\nWHERE COUNTRY='SPAIN' AND CUSTOMERNAME LIKE 'G%';",
     "Errors fixed: A SQL statement can only have <b>one WHERE clause</b> — the query above accidentally repeats it, which is a syntax error. "
     "Also fixed the typo CUSTIOMERnAME → CUSTOMERNAME. The corrected query returns Spanish customers whose name starts with 'G'.", False),
    ("SELECT * FROM CUSTOMERS\nWHERE COUNTRY ='SPAIN' AND (CUSTOMENAME LIKE 'G%' OR CUSTOMERNAME LIKE 'R%')",
     "SELECT * FROM CUSTOMERS\nWHERE COUNTRY='SPAIN' AND (CUSTOMERNAME LIKE 'G%' OR CUSTOMERNAME LIKE 'R%');",
     "Error fixed: CUSTOMENAME → CUSTOMERNAME (missing 'R'). Parentheses correctly group the OR condition so it reads: country is Spain AND (name starts with G OR name starts with R).", False),
    ("SELCT * FROM CUSTOMERS\nWHERE COUNTRY=SPAIN AND CUTOMERS NAME LIKE 'G%'",
     "SELECT * FROM CUSTOMERS\nWHERE COUNTRY='SPAIN' AND CUSTOMERNAME LIKE 'G%';",
     "Errors fixed: SELCT → SELECT; SPAIN must be quoted as 'SPAIN' since it's a text literal; 'CUTOMERS NAME' (misspelled, and split into two words) → CUSTOMERNAME.", False),
    ("SELECT * FROM CUSTOMERS\nWHERE CITY='BERLIN' OR CUSTOMER_NAME LIKE 'G%'", None,
     "Correct. Returns rows where the city is Berlin <i>or</i> the customer name starts with G (matches either condition).", True),
    ("SELECT * FROM CUSTOMERS\nWHERE CITY='BERLIN' OR",
     "SELECT * FROM CUSTOMERS\nWHERE CITY='BERLIN' OR CUSTOMER_NAME LIKE 'G%';",
     "Error fixed: the WHERE clause is incomplete — OR must be followed by a second condition. Added an example second condition to complete the statement.", False),
    ("SELECT * FROM CUSTOMERS\nWHERE NOT COUNTRY ='SPAIN'", None,
     "Correct. Returns every customer whose country is NOT Spain. (Equivalent to WHERE COUNTRY <> 'SPAIN'.)", True),
    ("SELECT * FROM CUSTOMERS\nWHERE CUSTOMERID NOT BETWEEN 10 AND 60;", None,
     "Correct. Excludes customers with an ID from 10 to 60 inclusive.", True),
    ("SELECT * FROM Customers\nWHERE NOT CustomerID > 50;", None,
     "Correct. Equivalent to WHERE CustomerID <= 50.", True),
]))

# 3. INSERT INTO ---------------------------------------------------------
sections.append(("3. INSERT INTO", [
    ("INSERT INTO CUSTOMERS\nVALUES('CARDINAL',ROMFMF BE ERICSON,'SDDDDDSDFE','DFFFFDF')",
     "INSERT INTO CUSTOMERS\nVALUES ('Cardinal', 'Tom B. Ericson', 'Skagen 21', 'Stavanger');",
     "Error fixed: every text value must be wrapped in quotes. <b>ROMFMF BE ERICSON</b> was left unquoted, which SQL would try to read as column/table names and fail on the spaces. "
     "Also note: when column names are omitted, the VALUES list must supply a value for <i>every</i> column, in the table's exact column order.", False),
    ("INSERT INTO CUSTOMERS(CUSTOMERS_NAME,CUSTOMERSNAME,ADDRESS,CITY,POSTALCODE,COUNTRY)\nVALUES\n('CCCC','3EWER3R4','DSDFFS),\n(),\n();",
     "INSERT INTO CUSTOMERS (CustomerName, ContactName, Address, City, PostalCode, Country)\nVALUES ('Cardinal', 'Tom B. Erichsen', 'Skagen 21', 'Stavanger', '4006', 'Norway');",
     "Errors fixed: (1) CUSTOMERS_NAME and CUSTOMERSNAME are duplicate/garbled column names — the standard columns are CustomerName and ContactName. "
     "(2) The string 'DSDFFS) is missing its closing quote. (3) The column list names 6 columns, so each VALUES row needs exactly 6 values — the empty () rows are invalid. Rewritten as one complete, valid row.", False),
]))

# 4. IS NOT NULL --------------------------------------------------------
sections.append(("4. Filtering with IS NOT NULL", [
    ("SELECT CUSTOMER_NAME,CONTACT_NAME,ADRESS\nFROM CUSTOMERS\nWHERE ADRESS IS NOT NULL;",
     "SELECT CUSTOMER_NAME, CONTACT_NAME, ADDRESS\nFROM CUSTOMERS\nWHERE ADDRESS IS NOT NULL;",
     "Error fixed: ADRESS is misspelled — it should be ADDRESS (double D). Column names must be spelled exactly as defined in the table. "
     "IS NOT NULL filters out rows where that column has no value.", False),
]))

# 5. UPDATE ---------------------------------------------------------------
sections.append(("5. UPDATE", [
    ("UPDATE CUSTOMERS\nSET CONTACTNAME ='NBSDJDEW' ,CITY='LONDOM'\nWHERE CUSTOMERID=1;", None,
     "Syntactically correct (updates the contact name and city of the customer with ID 1). 'LONDOM' looks like a typo for 'LONDON' — worth double-checking the data value itself.", True),
    ("UPDATE CUSTOMERS\nSET CONTACTNAME='jUAN'\nWHERE COUNTRY='MEXIXCO;",
     "UPDATE CUSTOMERS\nSET CONTACTNAME='Juan'\nWHERE COUNTRY='Mexico';",
     "Errors fixed: the string 'MEXIXCO is missing its closing quote, which would cause a syntax error, and MEXIXCO is a misspelling of MEXICO.", False),
    ("UPDATE CUSTOMERS\nSET CONTACT_NAME='JAUN';",
     "UPDATE CUSTOMERS\nSET CONTACT_NAME='Juan'\nWHERE CUSTOMERID = 1; -- always include a WHERE clause",
     "Critical error: this UPDATE has <b>no WHERE clause</b>, so it will overwrite CONTACT_NAME for <i>every row in the table</i>, not just one customer. "
     "Always include a WHERE clause when updating, unless you genuinely intend to change every row.", False),
]))

# 6. DELETE / DROP ---------------------------------------------------------
sections.append(("6. DELETE & DROP TABLE", [
    ("DELETE FROM CUSTOMERS\nWHERE CUSTOMERS_NAME=''ALFRED'",
     "DELETE FROM CUSTOMERS\nWHERE CUSTOMERNAME='Alfred';",
     "Errors fixed: an extra stray quote appears before ALFRED ('' ALFRED instead of 'ALFRED'), the closing quote and semicolon were missing, and the column name is CUSTOMERNAME (no underscore/S).", False),
    ("DELETE FROM CUSTOMERS// FOR DELETINGTHE TABLE",
     "DELETE FROM CUSTOMERS; -- deletes all rows, but keeps the table structure",
     "Errors fixed: '//' is not a valid SQL comment — use '--' for a single-line comment or /* ... */ for a block comment. "
     "Also a conceptual correction: DELETE FROM CUSTOMERS with no WHERE clause removes <i>all rows</i> of data, but it does <b>not</b> delete the table itself — use DROP TABLE for that.", False),
    ("DROP TABLE CUSTOMERS;", None,
     "Correct. Permanently deletes the entire CUSTOMERS table, including its structure and all data. Use with caution — this cannot be undone.", True),
]))

# 7. Aggregate functions ----------------------------------------------------
sections.append(("7. Aggregate Functions: MIN, MAX, COUNT, SUM, AVG", [
    ("SELECT MIN(PRICE)\nFROM PRODUCTS", None, "Correct. Returns the lowest value in the PRICE column.", True),
    ("SELECT MIN(RATE)\nFROM PRODUCTS\nWHERE TYPE=CYCLE",
     "SELECT MIN(PRICE)\nFROM PRODUCTS\nWHERE TYPE='Cycle';",
     "Errors fixed: RATE is not a column used elsewhere in this set — PRICE is the consistent column name. CYCLE is a text value and must be quoted as 'Cycle', otherwise SQL looks for a column called CYCLE and fails.", False),
    ("SELECT MIN(PRICE) AS SMALLEST_PRICE\nFROM PRDOUCTS",
     "SELECT MIN(PRICE) AS SMALLEST_PRICE\nFROM PRODUCTS;",
     "Error fixed: PRDOUCTS → PRODUCTS (letters transposed).", False),
    ("SELECT MIN(BIRTHADTE) AS EARLISTBITHDATE\nFROM EMPLOYEES;",
     "SELECT MIN(BirthDate) AS EarliestBirthDate\nFROM Employees;",
     "Errors fixed: BIRTHADTE → BirthDate and the alias EARLISTBITHDATE → EarliestBirthDate (both misspelled).", False),
    ("SELECT COUNT(*)\nFROM PRODUCTS", None, "Correct. Counts the total number of rows in PRODUCTS.", True),
    ("SELCET SUM(QUANTITRY)\nFROM ORDERDEATAILS\nWHERE PRODUCT ID='12';",
     "SELECT SUM(QUANTITY)\nFROM ORDERDETAILS\nWHERE PRODUCTID=12;",
     "Errors fixed: SELCET → SELECT; QUANTITRY → QUANTITY; ORDERDEATAILS → ORDERDETAILS; 'PRODUCT ID' contains an illegal space and should be one word, PRODUCTID; and since an ID is numeric, '12' should not be quoted as text.", False),
    ("SELECT SUM(QUANTITY) AS TOTAL\nFROM PRODUCTS",
     "SELECT SUM(QUANTITY) AS TOTAL\nFROM ORDERDETAILS;",
     "Logical fix: QUANTITY (of items ordered) belongs to the ORDERDETAILS table, not PRODUCTS. The query is syntactically valid either way, but only meaningful against the correct table.", False),
    ("SELECT OrderID, SUM(Quantity) AS [Total Quantity]\nFROM OrderDetails\nGROUP BY OrderID;", None,
     "Correct. For each order, totals the quantity of all items in that order. The square brackets let the alias contain a space (SQL Server / MS Access syntax).", True),
    ("SELECT AVG(PRICE)\nFROM PRODUCTS", None, "Correct. Returns the average value of the PRICE column.", True),
    ("SELECT AVG(COLUMN)\nFROM PRODUCTS\nWHERE",
     "SELECT AVG(PRICE)\nFROM PRODUCTS\nWHERE PRICE > 0;",
     "Errors fixed: 'COLUMN' is a placeholder, not a real column name — replaced with PRICE. The WHERE clause was also left empty with no condition after it, which is a syntax error; a sample condition was added to complete it.", False),
]))

# 8. LIKE wildcards -----------------------------------------------------
sections.append(("8. LIKE & Wildcards", [
    ("SELECT * FROM CUSTOMERS\nWHERE CUSTOMERSNAMW LIKE 'A%'",
     "SELECT * FROM CUSTOMERS\nWHERE CUSTOMERNAME LIKE 'A%';",
     "Error fixed: CUSTOMERSNAMW → CUSTOMERNAME. Returns customers whose name starts with 'A'.", False),
    ("SELECT * FROM CUSTOMERS\nWHERE CITY LIKE \"%ON%\"",
     "SELECT * FROM CUSTOMERS\nWHERE CITY LIKE '%ON%';",
     "Style fix: standard SQL string literals use single quotes; double quotes are reserved for identifiers in most databases (Postgres, standard SQL) though MySQL tolerates them. Using single quotes is the safe, portable choice.", False),
    ("SELECT * FROM CUSTOMERS\nWHERE CUSTOMERS LIKE \"lA%\"",
     "SELECT * FROM CUSTOMERS\nWHERE CUSTOMERNAME LIKE 'A%';",
     "Errors fixed: CUSTOMERS is the table name, not a column — the column should be CUSTOMERNAME. The pattern 'lA%' had a stray lowercase 'l' — corrected to 'A%'. Switched to single quotes.", False),
    ("SELECT * FROM CUSTOMER\nWHERE CUSTOMERS",
     "SELECT * FROM CUSTOMERS\nWHERE CUSTOMERNAME LIKE 'A%';",
     "Error fixed: the WHERE clause is incomplete — a condition (column, operator, value) is required, not just a bare word. Completed with a sample condition.", False),
    ("SELECT * FROM CUSTOMER\nWHERE CUSTOMERSNAME LIKE '[BSP]%'",
     "SELECT * FROM CUSTOMERS\nWHERE CUSTOMERNAME LIKE '[BSP]%';",
     "Minor fix: table name standardized to CUSTOMERS and column to CUSTOMERNAME. The pattern itself is valid in SQL Server / MS Access and matches names starting with B, S, or P (bracket-list wildcard is not supported in MySQL).", False),
    ("SELECT * FROM CUSTOMER\nWHERE CUSTOMERNAME LIKE '[A-F]'",
     "SELECT * FROM CUSTOMERS\nWHERE CUSTOMERNAME LIKE '[A-F]%';",
     "Error fixed: without a trailing %, this pattern only matches a single character in the range A–F, i.e. one-letter names. Adding % after the range matches any name starting with A through F.", False),
    ("SELECT * FROM CUSTOMERS\nWHERE CUSTOMERS LIKE 'A___%'",
     "SELECT * FROM CUSTOMERS\nWHERE CUSTOMERNAME LIKE 'A___%';",
     "Error fixed: CUSTOMERS (table name) → CUSTOMERNAME (column name). The underscores each match exactly one character, so this finds names starting with 'A' that are at least 4 characters long.", False),
    ("SELECT * FROM CUSTOMERS\nWHERE COUNTRY LIKE 'sPAIN';", None,
     "Correct, though unusual: with no % or _ wildcard, LIKE behaves just like an exact match (=). Matching is typically case-insensitive depending on the database's collation, so 'sPAIN' would still match 'Spain'.", True),
]))

# 9. IN & BETWEEN ---------------------------------------------------------
sections.append(("9. IN & BETWEEN", [
    ("SELECT * FROM CUSTOMERS\nWHERE COUNTRY IN ('GERMANY','fRANCE','UK')", None,
     "Correct. Returns customers located in any of the three listed countries — a shorthand for multiple OR conditions.", True),
    ("SELECT column_name(s)\nFROM table_name\nWHERE column_name IN (value1, value2, ...);", None,
     "Reference template for the IN operator — not an actual query, just the general syntax pattern.", True),
    ("SELECT * FROM PRODUCTS\nWHERE PRICE BETWWEN 10 AND 20",
     "SELECT * FROM PRODUCTS\nWHERE PRICE BETWEEN 10 AND 20;",
     "Error fixed: BETWWEN → BETWEEN. Returns products priced from 10 to 20, inclusive.", False),
    ("SELECT * FROM PRODUCTS\nWHERE PRICE NOT BETWWENN 10 AND 20",
     "SELECT * FROM PRODUCTS\nWHERE PRICE NOT BETWEEN 10 AND 20;",
     "Error fixed: BETWWENN → BETWEEN. Returns products priced outside the 10–20 range.", False),
    ("SELECT * FROM PRODUCTS\nWHERE PRICE BERWWEN 10 AND 20\nAND CATEGOTY_ID IN (10,20,202);",
     "SELECT * FROM PRODUCTS\nWHERE PRICE BETWEEN 10 AND 20\nAND CATEGORY_ID IN (10,20,202);",
     "Errors fixed: BERWWEN → BETWEEN, and CATEGOTY_ID → CATEGORY_ID (letters transposed). Combines a BETWEEN range with an IN list using AND.", False),
]))

# 10. Aliases & Joins -------------------------------------------------------
sections.append(("10. Column Aliases", [
    ("SELECT CUSTOMERiD AS ID AND CUSTOMER_NAME AS NAME\nFFROM CUSTOMERS",
     "SELECT CUSTOMERID AS ID, CUSTOMER_NAME AS NAME\nFROM CUSTOMERS;",
     "Errors fixed: columns in a SELECT list must be separated with a comma, not AND — AND is a logical operator for WHERE clauses, not a list separator. Also FFROM → FROM.", False),
]))

sections.append(("11. JOINs", [
    ("SELECT COLUMN NAME\nFROM TABLE1 INNER JOIN TABLE2\nON TABLE1.COLUMN_NAME=TABLE2.COLUMN_NAME", None,
     "General reference syntax for an INNER JOIN — returns only rows that have matching values in both tables. ('COLUMN NAME' here is a placeholder for a real column name with no space.)", True),
    ("SELECT PRODUCT_ID,COLUMN2,COLUMN3\nFROM PRDOCTS INNER JOIN \nON PRODUCTS.CUSTOMERID = CUSTOMERS.CUSTOMERID",
     "SELECT PRODUCT_ID, COLUMN2, COLUMN3\nFROM PRODUCTS INNER JOIN CUSTOMERS\nON PRODUCTS.CUSTOMERID = CUSTOMERS.CUSTOMERID;",
     "Errors fixed: PRDOCTS → PRODUCTS, and the second table name was missing entirely after INNER JOIN (the ON clause referenced CUSTOMERS but the JOIN never named it). Every INNER JOIN needs the form 'JOIN <table> ON <condition>'.", False),
    ("SELECT COLUMN_NAME \nFROM TABLE1 LEFT JOIN TABLE 2\nON TABLE1.COLUMNNAME=TABLE2.COLUMNNAME",
     "SELECT COLUMN_NAME\nFROM TABLE1 LEFT JOIN TABLE2\nON TABLE1.COLUMN_NAME = TABLE2.COLUMN_NAME;",
     "Error fixed: 'TABLE 2' contains an illegal space — an unquoted identifier cannot contain a space; it must be one word, TABLE2. LEFT JOIN keeps all rows from TABLE1 even when there's no match in TABLE2.", False),
]))

sections.append(("12. UNION", [
    ("SELECT COLUMN_NAME \nFROM TABLE1\nUNION\nSELECT COLUMNN_NAME\nFROM TABLE2",
     "SELECT COLUMN_NAME\nFROM TABLE1\nUNION\nSELECT COLUMN_NAME\nFROM TABLE2;",
     "Error fixed: COLUMNN_NAME → COLUMN_NAME. For UNION to work, both SELECT statements must return the same number of columns, in a compatible order and data type — using matching column names on each side avoids confusion, even though UNION matches by position, not name.", False),
]))

# 13. GROUP BY / HAVING -----------------------------------------------------
sections.append(("13. GROUP BY & HAVING", [
    ("SELECT  COUNTRY ,COUNT(CUSTOMERID) AS NO_OF_CUSTOMERS\nFROM CUSTOMERS\nGROUP BY COUNTRY", None,
     "Correct. Counts how many customers are in each country.", True),
    ("SELECT Country, COUNT(CustomerID) AS [Number of Customers]\nFROM Customers\nGROUP BY Country\nORDER BY COUNT(CustomerID) DESC;", None,
     "Correct. Same idea, additionally sorted so the countries with the most customers appear first.", True),
    ("SELECT COUNTRY,COUNT(CUSTOMER) AS NUMBER\nFROM CUSTOMERS\nGROUP BY COUNTRY\nHAVING COUNT(CUSTOMER_ID)>5",
     "SELECT COUNTRY, COUNT(CUSTOMERID) AS NUMBER_OF_CUSTOMERS\nFROM CUSTOMERS\nGROUP BY COUNTRY\nHAVING COUNT(CUSTOMERID) > 5;",
     "Errors fixed: the SELECT list used COUNT(CUSTOMER) while HAVING used COUNT(CUSTOMER_ID) — these should reference the same real column, CUSTOMERID, consistently. "
     "Also renamed the alias NUMBER to NUMBER_OF_CUSTOMERS, since NUMBER is a reserved/ambiguous word in some databases. HAVING filters groups (after grouping), unlike WHERE which filters individual rows before grouping.", False),
]))

# 14. Database/Table DDL -----------------------------------------------------
sections.append(("14. Creating & Dropping Databases / Tables", [
    ("CREATE DATABASE TESTDB;", None, "Correct. Creates a new, empty database named TESTDB.", True),
    ("SHOW DATABASES;", None, "Correct (MySQL syntax). Lists all databases on the server.", True),
    ("DROP DATABASE TESTDB;", None, "Correct. Permanently deletes the TESTDB database and everything in it.", True),
    ("CREATE TABLE TAESR(\nCOLUMN1 DATATYPE CONTRSANT,\nCOLUMN2 DATATYPE CONSTRAINT\n);",
     "CREATE TABLE Users (\n  Column1 datatype constraint,\n  Column2 datatype constraint\n);",
     "Errors fixed: TAESR is a garbled table name — replaced with a plausible one, Users. CONTRSANT → CONSTRAINT (typo). "
     "Remember DATATYPE/constraint here are placeholders — in a real table you'd write something like 'INT PRIMARY KEY' or 'VARCHAR(100) NOT NULL'.", False),
    ("CREATE TABLSE GERMAN AS\nSELECT COLUM1N,COLUMN2\nFROM CUSTOMERS\nWHERE COUNTRY='GERMANY'",
     "CREATE TABLE GERMAN_CUSTOMERS AS\nSELECT COLUMN1, COLUMN2\nFROM CUSTOMERS\nWHERE COUNTRY='Germany';",
     "Errors fixed: TABLSE → TABLE, COLUM1N → COLUMN1, missing semicolon added. Note: 'CREATE TABLE ... AS SELECT' works in MySQL/PostgreSQL; SQL Server instead uses 'SELECT ... INTO new_table FROM ...'.", False),
    ("DROP TABLE IF EXIST CUSTOMERS;",
     "DROP TABLE IF EXISTS CUSTOMERS;",
     "Error fixed: EXIST → EXISTS. IF EXISTS prevents an error if the table is already gone.", False),
]))

# 15. ALTER TABLE -----------------------------------------------------------
sections.append(("15. ALTER TABLE", [
    ("ALTER TABLE CUSTOMERS\nADD eMAIL VARCHAR(255)", None,
     "Correct. Adds a new EMAIL column (SQL keywords/identifiers are case-insensitive in most databases).", True),
    ("ALTER TABLE CONSUE\nDROP COLUMNN PRICE",
     "ALTER TABLE PRODUCTS\nDROP COLUMN PRICE;",
     "Errors fixed: CONSUE is not a table used elsewhere — replaced with PRODUCTS (which has a PRICE column in this set). COLUMNN → COLUMN.", False),
    ("ALTER TABLE DESIGH\nRENAME COLUMN EDGE TO NEW_EDGE;",
     "ALTER TABLE DESIGN\nRENAME COLUMN EDGE TO NEW_EDGE;",
     "Error fixed: DESIGH → DESIGN. Supported in MySQL 8+, PostgreSQL, and SQL Server 2016+.", False),
    ("ALTER TABLE CUSTOMER\nMODIFY EMAIL VARCHAR(100) NOT NULL;",
     "ALTER TABLE CUSTOMERS\nMODIFY EMAIL VARCHAR(100) NOT NULL; -- MySQL syntax",
     "Minor fix: table name standardized to CUSTOMERS. Note MODIFY is MySQL-specific; SQL Server instead uses ALTER COLUMN, and PostgreSQL uses ALTER COLUMN ... TYPE / SET NOT NULL as separate clauses.", False),
    ("ALTER TABLE TABLE_NAME\nALTER COLUMN COLUMN_NAME NEW_DATATYPE CONSTRAINT;", None,
     "Reference template (SQL Server / PostgreSQL syntax) for changing a column's data type.", True),
    ("ALTER TABLE Persons\nADD DateOfBirth date;", None, "Correct. Adds a new date-type column.", True),
]))

# 16. CREATE VIEW -------------------------------------------------------------
sections.append(("16. CREATE VIEW", [
    ("CREATE VIEW VIEW_NAME AS\nSELECT column1, column2, ...\nFROM table_name\nWHERE condition", None,
     "Reference template. A VIEW is a saved, reusable virtual table defined by a query — it doesn't store data itself, just the query definition.", True),
]))

# 17. Practice Set 2: Employees / Students -----------------------------------
sections.append(("17. Practice Set 2 — Employees & Students", [
    ("SELECT * from Employees where salary >50000;", None, "Correct. Lists employees earning more than 50,000.", True),
    ("SELECT DISTINCT DEPARTMENT FROM Employees", None, "Correct. Lists each unique department once.", True),
    ("SELECT * from Employees\nORDER BY salary DESC", None, "Correct. Highest-paid employees first.", True),
    ("SELECT COUNT(*) FROM Employees", None, "Correct. Total number of employees.", True),
    ("SELECT DEPARTMENT ,AVG(salary) AS AVG_SALAARY\nFROM EMPLLYEES \nGROUP BY DEPARTMENT",
     "SELECT DEPARTMENT, AVG(salary) AS AVG_SALARY\nFROM Employees\nGROUP BY DEPARTMENT;",
     "Errors fixed: AVG_SALAARY → AVG_SALARY, EMPLLYEES → Employees (both typos).", False),
    ("SELECT DEPARTMENT ,COUNT(*)\nFROM Employees\nGROUP BY DEPARTMENT\nHAVING COUNT(*)>5", None,
     "Correct. Shows only departments with more than 5 employees.", True),
    ("INSERT INTO Employees(NAME,DEPARTMENT,salary)\nVALUES('DFDF','DSFF',44334)", None,
     "Correct syntax. Inserts one new employee row with the three specified column values.", True),
    ("UPDATE EMPLLYEES\nSET salary= 800000\nWHERE ID=12;",
     "UPDATE Employees\nSET salary=800000\nWHERE ID=12;",
     "Error fixed: EMPLLYEES → Employees.", False),
    ("DELETE FROM EMPLLYEES\nWHERE ID=23",
     "DELETE FROM Employees\nWHERE ID=23;",
     "Error fixed: EMPLLYEES → Employees.", False),
    ("CREATE TABLE STUDENTS(\n  ID INT PRIMARY KEY,\n  NAME \n)",
     "CREATE TABLE STUDENTS (\n  ID INT PRIMARY KEY,\n  NAME VARCHAR(100)\n);",
     "Error fixed: the NAME column was left with no data type, which is invalid — every column needs a type. Added VARCHAR(100) as a reasonable choice for a name field.", False),
    ("ALTER TABLE STUDENTS\nADD COLUMN PHONE VARCHAR(20);", None, "Correct. Adds a PHONE column.", True),
    ("ALTER TABLE STUDENTS \nDROP COLUMN PHONE", None, "Correct. Removes the PHONE column.", True),
    ("ALTER TABLE STUDENTS\n RENAME COLUMN AGE TO STUDENTS_AGE", None,
     "Syntactically correct. (Note: an AGE column would need to already exist on STUDENTS for this to succeed — it wasn't part of the original CREATE TABLE above.)", True),
    ("ALTER TABLE EMPLLYEES\nALTER COLUMN NAMWE VARCHAR(100)",
     "ALTER TABLE Employees\nALTER COLUMN NAME VARCHAR(100); -- SQL Server syntax",
     "Errors fixed: EMPLLYEES → Employees, NAMWE → NAME.", False),
    ("ALTER TABLE EMPLLYEES\nMODIFY COLUMN NAME VARCHAR(80);",
     "ALTER TABLE Employees\nMODIFY COLUMN NAME VARCHAR(80); -- MySQL syntax",
     "Error fixed: EMPLLYEES → Employees.", False),
    ("ALTER TABLE EMPLLYEES\nADD EMAIL VARCHAR(255);",
     "ALTER TABLE Employees\nADD EMAIL VARCHAR(255);",
     "Error fixed: EMPLLYEES → Employees.", False),
    ("ALTER TABLE CUSTOMERS\nDROP COLUMN EMAIL;", None, "Correct. Removes the EMAIL column.", True),
    ("ALTER TABLE EMAIL\nRENAME COLUMN NAME TO NEW_NAME;",
     "ALTER TABLE Employees\nRENAME COLUMN NAME TO NEW_NAME;",
     "Error fixed: EMAIL was used as a table name, but EMAIL is a column, not a table, elsewhere in this set — replaced with a real table, Employees.", False),
    ("ALTER TABLE table_name\nRENAME COLUMN old_name to new_name;", None,
     "Reference template — correct general syntax.", True),
    ("ALTER TABLE CUSTOMERS\nMODIFY EMAIL VARCHAR(200);", None,
     "Correct (MySQL syntax). Widens the EMAIL column to hold up to 200 characters.", True),
    ("ALTER TABLE CUSTOMERS\nRENAME TO CLIENTS", None,
     "Correct. Renames the CUSTOMERS table to CLIENTS.", True),
]))

# 18. Command summary ---------------------------------------------------------
sections.append(("18. SQL Command Reference List", [
    ("SELECT\nUPDATE\nDELETE\nINSERT INTO\nCREATE DATABASES\nALTER DATABASES\nCREATE TABLE\nALTER TABLE\nDROP TABLE\nCREATE INDEX\nDROP INDEX",
     "SELECT\nUPDATE\nDELETE\nINSERT INTO\nCREATE DATABASE\nALTER DATABASE\nCREATE TABLE\nALTER TABLE\nDROP TABLE\nCREATE INDEX\nDROP INDEX",
     "Error fixed: the keywords are CREATE DATABASE and ALTER DATABASE (singular) — 'DATABASES' is only used in the MySQL command SHOW DATABASES, not in CREATE/ALTER statements.", False),
]))

# 19. Final block ---------------------------------------------------------------
sections.append(("19. DISTINCT & COUNT Recap", [
    ("SELECT * FROM CUSTOMERS;", None, "Correct. Returns all columns and rows.", True),
    ("SELECT DISTINCT COUNTRY FROM CUSTOMERS;", None, "Correct. Lists each unique country once.", True),
    ("SELECT COUNTRY FROM CUSTOMERS;", None, "Correct. Lists the country of every customer (duplicates included).", True),
    ("SELECT COUNT(DISTINCT COUNTRY) FROM CUSTOMERS;", None, "Correct. Counts how many unique countries appear.", True),
    ("SELECT * FROM CUSTOMERS\nWHERE CUSTOMERID>80;", None, "Correct. Returns customers with an ID greater than 80.", True),
]))

# ---------------------------------------------------------------------------
# BUILD PDF
# ---------------------------------------------------------------------------

doc = SimpleDocTemplate(
    "/home/claude/SQL_Queries_Corrected.pdf",
    pagesize=letter,
    topMargin=0.7*inch, bottomMargin=0.7*inch,
    leftMargin=0.6*inch, rightMargin=0.6*inch,
    title="SQL Practice Queries - Corrected with Explanations"
)

story = []

story.append(Paragraph("SQL Practice Queries", title_style))
story.append(Paragraph("Corrected, verified, and explained line by line", subtitle_style))
story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#2d3561"), spaceAfter=14))

intro = ("This document reviews every query you provided. Each one is checked for syntax and logic errors. "
         "Where a query was already correct, it is shown once with a short explanation of what it does. "
         "Where a query had a mistake, you'll see the <b>Original</b> (as written), the <b>Corrected</b> version, "
         "and an explanation of exactly what was wrong and why the fix works.")
story.append(Paragraph(intro, explain_style))
story.append(Spacer(1, 6))

legend_data = [
    [Paragraph("<font color='#2b7a0b'><b>&#10003; Correct</b></font>", styles['Normal']),
     Paragraph("Query was valid as written — shown with a verified badge.", explain_style)],
    [Paragraph("<font color='#a4133c'><b>&#10007; Original</b></font>", styles['Normal']),
     Paragraph("Query as provided, containing an error.", explain_style)],
    [Paragraph("<font color='#2b7a0b'><b>&#10003; Corrected</b></font>", styles['Normal']),
     Paragraph("The fixed, working version of that query.", explain_style)],
]
legend_table = Table(legend_data, colWidths=[1.3*inch, 4.8*inch])
legend_table.setStyle(TableStyle([
    ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
]))
story.append(legend_table)
story.append(Spacer(1, 4))

item_counter = 0
for sec_title, items in sections:
    flow = [Paragraph(sec_title, section_style)]
    story.extend(flow)
    for original, corrected, explanation, ok in items:
        item_counter += 1
        block = []
        block.append(Paragraph(f"Query {item_counter}", item_num_style))
        if ok:
            block.append(Paragraph("&#10003; VERIFIED CORRECT", label_ok))
            block.append(pre(escape(original), code_right_style))
        else:
            block.append(Paragraph("&#10007; ORIGINAL (contains an error)", label_wrong))
            block.append(pre(escape(original), code_wrong_style))
            block.append(Paragraph("&#10003; CORRECTED", label_right))
            block.append(pre(escape(corrected), code_right_style))
        block.append(Paragraph(explanation, explain_style))
        story.append(KeepTogether(block))

doc.build(story)
print("PDF built successfully. Total queries:", item_counter)