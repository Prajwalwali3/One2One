# MySQL Setup Guide for One2One Tracker

## 1️⃣ Prerequisites
Ensure MySQL Server is installed on your system. If not, download and install from: https://dev.mysql.com/downloads/mysql/

## 2️⃣ Verify MySQL Installation
Open Command Prompt/PowerShell and verify MySQL is installed:
```bash
mysql --version
```

## 3️⃣ Start MySQL Server (if not running)
For Windows:
```bash
# If MySQL is installed as a service, it should auto-start
# Or start it manually:
net start MySQL80
```

## 4️⃣ Create Database and User

Open MySQL Command Line Client or use PowerShell:

### Option A: Using MySQL Command Line Client
```bash
mysql -u root
```

Then run these SQL commands:
```sql
-- Create database
CREATE DATABASE one2one_db;

-- Create user (replace 'your_password' with a strong password)
CREATE USER 'one2one_user'@'localhost' IDENTIFIED BY 'your_password';

-- Grant all privileges
GRANT ALL PRIVILEGES ON one2one_db.* TO 'one2one_user'@'localhost';

-- Apply the changes
FLUSH PRIVILEGES;

-- Exit
EXIT;
```

### Option B: Using PowerShell directly
```bash
mysql -u root -e "CREATE DATABASE one2one_db;"
mysql -u root -e "CREATE USER 'one2one_user'@'localhost' IDENTIFIED BY 'your_password';"
mysql -u root -e "GRANT ALL PRIVILEGES ON one2one_db.* TO 'one2one_user'@'localhost';"
mysql -u root -e "FLUSH PRIVILEGES;"
```

## 5️⃣ Update Connection String in app.py

The connection string is already configured as:
```python
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:@localhost:3306/one2one_db"
```

### Using Default (no password for root):
```
mysql+pymysql://root:@localhost:3306/one2one_db
```

### Using Custom User and Password:
```
mysql+pymysql://one2one_user:your_password@localhost:3306/one2one_db
```

**Where:**
- `one2one_user` = MySQL username
- `your_password` = MySQL password
- `localhost` = MySQL host (default is localhost)
- `3306` = MySQL port (default is 3306)
- `one2one_db` = Database name

## 6️⃣ Install Python Packages

Install the required packages:
```bash
pip install -r requirements.txt
```

## 7️⃣ Initialize Database Tables

Run the Flask app, which will automatically create all tables:
```bash
python app.py
```

The app will:
- Connect to MySQL
- Create the `users` table (if doesn't exist)
- Create the `one_to_ones` table (if doesn't exist)
- Seed the default admin and team members

## 8️⃣ Verify Database Tables

Connect to MySQL and verify tables were created:
```bash
mysql -u root -D one2one_db
```

Then run:
```sql
SHOW TABLES;
DESCRIBE users;
DESCRIBE one_to_ones;
```

## 9️⃣ Troubleshooting

### Error: "Access denied for user 'root'@'localhost'"
- Check if MySQL is running: `mysql -u root`
- If password is required, update the connection string with your password
- Verify username and password are correct

### Error: "Can't connect to MySQL server on 'localhost'"
- MySQL server is not running
- Start the service: `net start MySQL80`
- Check if port 3306 is correct

### Error: "Unknown database 'one2one_db'"
- Run the CREATE DATABASE command above
- Verify the database name matches in app.py

### Tables don't exist
- Delete any existing `one2one.db` SQLite file (if present)
- Restart the app: `python app.py`
- The app will auto-create tables on startup

## 🔟 Data Migration from SQLite (Optional)

If you want to migrate existing SQLite data to MySQL:

```bash
# Backup your SQLite data
copy one2one.db one2one.db.backup

# Configure app.py to use MySQL (already done)

# Start app to create MySQL tables
python app.py

# The tables will be created but empty
# For data migration, you'll need to export/import manually
# or use a migration tool
```

## ✅ Quick Verification

```bash
# Open PowerShell
mysql -u root -D one2one_db -e "SELECT COUNT(*) FROM users;"
```

You should see at least 5 users (admin + 4 team members).

---

## 📌 Connection String Reference

Current configuration in `app.py`:
```python
"mysql+pymysql://root:@localhost:3306/one2one_db"
```

Change `root` to your MySQL username and add password if needed:
```python
"mysql+pymysql://username:password@localhost:3306/one2one_db"
```
