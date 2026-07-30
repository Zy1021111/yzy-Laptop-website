-- Published products with their currently active lowest offer.
SELECT p.name, pv.variant_name, o.currency, COALESCE(o.sale_price, o.list_price) AS price
FROM products AS p
JOIN product_variants AS pv ON pv.product_id = p.id
JOIN offers AS o ON o.variant_id = pv.id AND o.is_active
WHERE p.status = 'published'
ORDER BY price ASC;

-- Failed source records for reprocessing.
SELECT id, source_id, source_url, error_message, crawled_at
FROM source_records
WHERE parse_status = 'failed'
ORDER BY crawled_at DESC;
