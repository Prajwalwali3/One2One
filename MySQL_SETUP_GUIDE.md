# MySQL Server Installation & Setup Guide for One2One Tracker

## Problem
- MySQL Workbench and DBeaver cannot connect to `127.0.0.1:3306`
- Error: "Could not connect, server may not be running"
- Error: "Connection refused: getsockopt"

**Root Cause:** MySQL Server is not installed or not running on your Windows machine.

---

## Solution: Install MySQL Community Server

### Step 1: Download MySQL Community Server

1. Go to: https://dev.mysql.com/downloads/mysql/
2. Select **MySQL Community Server** (latest version 8.0+)
3. Choose **Windows (x86, 64-bit, ZIP Archive)** OR **Windows (x86, 64-bit, MSI Installer)**
   - **Recommended:** MSI Installer (easier setup)

### Step 2: Install MySQL Server

#### Using MSI Installer (Easy)
1. Run the `.msi` installer
2. Choose **Setup Type:**
   - Select "Developer Default" or "Server only"
3. Configure MySQL Server Setup:
   - Port: `3306` (default)
   - Config Type: `Development Machine`
   - MySQL as a Windows Service: **CHECK THIS BOX**
   - Service Name: `MySQL80` (or similar)
4. MySQL Server Configuration:
   - Authentication Method: Use Legacy Authentication (for compatibility)
   - MySQL Root Password: **Leave blank** (or set one you remember)
5. Apply configuration and finish

#### Using ZIP Archive (Manual)
1. Extract to `C:\MySQL\mysql-8.0.x\`
2. Open PowerShell as **Administrator**
3. Run:
   ```powershell
   cd C:\MySQL\mysql-8.0.x\bin
   mysqld --install MySQL80
   net start MySQL80
   ```

### Step 3: Verify Installation

Open PowerShell and run:

```powershell
netstat -aon | findstr 3306
```

**Expected output:** Should see `LISTENING` on `0.0.0.0:3306` or `127.0.0.1:3306`

If nothing shows, MySQL is not running. Start it:

```powershell
net start MySQL80
```

Or find the service name in Windows Services and start it manually.

---

## Step 4: Configure DBeaver Connection

1. Open **DBeaver**
2. Click **Database → New Database Connection**
3. Choose **MySQL** and click **Next**
4. Enter connection details:
   - **Server Host:** `localhost`
   - **Port:** `3306`
   - **Database:** Leave blank (we'll create it)
   - **Username:** `root`
   - **Password:** (leave blank if you didn't set one, or enter your password)
   - Check **Save password locally**
5. Click **Test Connection**
   - Should succeed now
6. Click **Finish**

---

## Step 5: Create One2One Database

1. In DBeaver, expand the MySQL connection
2. Right-click on your server → **SQL Editor → New SQL Script**
3. Copy and paste contents from: `mysql_schema.sql`
4. Execute the script (Ctrl+Enter)
5. Verify the `one2one` database and tables were created

---

## Step 6: Verify Flask App Connection

1. Open PowerShell in your project folder:
   ```powershell
   cd c:\Users\PrajwalNagendrappaWa\Desktop\One2one
   ```

2. Start the Flask app:
   ```powershell
   python app.py
   ```

3. Expected output:
   ```
   * Running on http://127.0.0.1:5000/
   ```

4. Open browser: `http://127.0.0.1:5000`

5. Login with:
   - Email: `admin@karix.com`
   - Password: `admin123`

---

## Troubleshooting

### Still getting "Connection refused"?

1. Check if MySQL service is running:
   ```powershell
   Get-Service MySQL80
   ```
   Look for `Running` status.

2. If not running, start it:
   ```powershell
   Start-Service MySQL80
   ```

3. If service doesn't exist, reinstall MySQL with the MSI installer.

### Port 3306 already in use?

```powershell
netstat -aon | findstr :3306
```

If someone else is using it, change MySQL port in `app.py`:
```python
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:@localhost:3307/one2one"
```

### Flask app cannot connect to MySQL?

1. Verify MySQL is running
2. Check database `one2one` exists in DBeaver
3. Check `app.py` has correct credentials:
   ```python
   app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:@localhost/one2one"
   ```
   If root has a password, change it to:
   ```python
   app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:YOUR_PASSWORD@localhost/one2one"
   ```

---

## Quick Reference Commands

| Task | Command |
|------|---------|
| Start MySQL | `net start MySQL80` |
| Stop MySQL | `net stop MySQL80` |
| Check status | `Get-Service MySQL80` |
| Verify port | `netstat -aon \| findstr 3306` |
| Connect with CLI | `mysql -u root -p` |

---

## Notes

- If you get errors during setup, check MySQL error logs in `C:\ProgramData\MySQL\MySQL Server 8.0\Data\`
- On Windows 11, you may need to run PowerShell as Administrator
- MySQL Workbench and DBeaver are just clients—they don't run the server
- Once MySQL is running, it will auto-start on Windows reboot (if installed as service)

---

## Next Steps

1. ✅ Install MySQL Community Server
2. ✅ Start MySQL service
3. ✅ Test connection with DBeaver
4. ✅ Run `mysql_schema.sql` to create database
5. ✅ Start Flask app: `python app.py`
6. ✅ Open app in browser and test
