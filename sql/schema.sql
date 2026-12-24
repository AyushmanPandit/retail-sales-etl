CREATE TABLE IF NOT EXISTS sales (
    sale_id   INT AUTO_INCREMENT PRIMARY KEY,
    retailer  VARCHAR(50)   NOT NULL,
    product   VARCHAR(100)  NOT NULL,
    quantity  INT           NOT NULL CHECK (quantity >= 0),
    price     DECIMAL(10,2) NOT NULL CHECK (price >= 0),
    sale_date DATE          NOT NULL,
    revenue   DECIMAL(12,2) NOT NULL
)
