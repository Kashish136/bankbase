-- Create database
CREATE DATABASE IF NOT EXISTS bankbase;
USE bankbase;

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL
);

-- Accounts table
CREATE TABLE IF NOT EXISTS accounts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    balance FLOAT DEFAULT 0,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Transactions table
CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    account_id INT,
    type VARCHAR(20),
    amount FLOAT,
    balance_after FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(account_id) REFERENCES accounts(id) ON DELETE CASCADE
);

-- Sample Data
INSERT INTO users (email, password) VALUES 
('alice@example.com','pass123'),
('bob@example.com','pass123');

INSERT INTO accounts (user_id, balance) VALUES 
(1, 10000),
(2, 5000);

INSERT INTO transactions (account_id, type, amount, balance_after) VALUES
(1,'deposit',5000,15000),
(1,'withdraw',2000,13000),
(2,'deposit',3000,8000),
(2,'withdraw',1000,7000);

-- Example Query 1: Get user account with join
SELECT u.id AS user_id, u.email, a.id AS account_id, a.balance
FROM users u
JOIN accounts a ON u.id = a.user_id;

-- Example Query 2: Get all transactions for a specific account
SELECT t.id, t.account_id, t.type, t.amount, t.balance_after, t.created_at
FROM transactions t
WHERE t.account_id = 1
ORDER BY t.created_at ASC;

-- Example Query 3: Dynamic account statement with join
SELECT u.email, a.id AS account_id, t.type, t.amount, t.balance_after, t.created_at
FROM users u
JOIN accounts a ON u.id = a.user_id
JOIN transactions t ON a.id = t.account_id
WHERE u.id = 1
ORDER BY t.created_at ASC;

-- Example Query 4: Grouped transaction summary (count & sum)
SELECT t.type, COUNT(*) AS total_transactions, SUM(t.amount) AS total_amount
FROM transactions t
JOIN accounts a ON t.account_id = a.id
WHERE a.user_id = 1
GROUP BY t.type;

-- Example Query 5: Get users with total balance > 10000
SELECT u.email, SUM(a.balance) AS total_balance
FROM users u
JOIN accounts a ON u.id = a.user_id
GROUP BY u.id, u.email
HAVING total_balance > 10000;

-- Example Query 6: Last transaction per account
SELECT t.account_id, t.type, t.amount, t.balance_after, t.created_at
FROM transactions t
WHERE t.created_at = (SELECT MAX(created_at) FROM transactions t2 WHERE t2.account_id = t.account_id);
