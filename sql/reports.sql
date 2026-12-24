-- Product-wise revenue
SELECT product, SUM(revenue) AS total_revenue
FROM sales GROUP BY product ORDER BY total_revenue DESC;

-- Retailer-wise revenue
SELECT retailer, SUM(quantity) AS units_sold, SUM(revenue) AS total_revenue
FROM sales GROUP BY retailer ORDER BY total_revenue DESC;

-- Monthly sales
SELECT YEAR(sale_date) AS sales_year, MONTH(sale_date) AS sales_month,
       SUM(revenue) AS total_sales
FROM sales
GROUP BY YEAR(sale_date), MONTH(sale_date)
ORDER BY sales_year, sales_month;

-- Top-selling product by quantity
SELECT product, SUM(quantity) AS units_sold
FROM sales GROUP BY product ORDER BY units_sold DESC LIMIT 1;
