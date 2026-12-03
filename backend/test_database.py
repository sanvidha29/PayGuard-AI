from database import save_transaction, get_transaction_history

# Save two test transactions
id1 = save_transaction("Rahul", 2000)
id2 = save_transaction("Rahul", 5000)

print("Saved transaction IDs:", id1, id2)

# Fetch Rahul's transaction history
history = get_transaction_history("Rahul")

print("\nRahul's Transaction History:")
for transaction in history:
    print(transaction)