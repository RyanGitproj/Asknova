/**
 * Returns a sample CSV File object with embedded sales data.
 * Columns: date, product, category, region, quantity, unit_price, revenue
 */
export function getSampleCsvFile(): File {
  const csvString = `date,product,category,region,quantity,unit_price,revenue
2024-01-05,Widget Pro,Electronics,North,42,29.99,1259.58
2024-01-12,CloudSync SaaS,Software,West,15,199.00,2985.00
2024-01-19,EcoBottle 500,Accessories,South,120,12.50,1500.00
2024-02-02,Widget Pro,Electronics,East,38,29.99,1139.62
2024-02-14,DataVault License,Software,North,8,499.00,3992.00
2024-02-28,EcoBottle 500,Accessories,West,95,12.50,1187.50
2024-03-10,Widget Pro,Electronics,South,55,29.99,1649.45
2024-03-18,CloudSync SaaS,Software,East,22,199.00,4378.00
2024-04-01,EcoBottle 500,Accessories,North,140,12.50,1750.00
2024-04-15,DataVault License,Software,West,11,499.00,5489.00`;

  return new File([csvString], 'sales_demo.csv', { type: 'text/csv' });
}
