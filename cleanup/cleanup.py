#!/usr/bin/env python3
"""
Stripe Test Data Cleanup Utility
================================
Simple utility to clean up all test data from Stripe dashboard.
"""

import stripe
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up Stripe using StripeClient
client = stripe.StripeClient(api_key=os.getenv('STRIPE_TEST_SECRET_KEY'))

def cleanup_all_test_data():
    """Clean up all test data from Stripe."""
    
    print("🧹 Cleaning up all Stripe test data...")
    print("=" * 40)
    
    # Delete all customers (this also deletes their subscriptions and payment methods)
    customers = client.v1.customers.list({"limit": 100})
    print(f"🗑️  Deleting {len(customers.data)} customers...")
    
    for customer in customers.data:
        try:
            client.v1.customers.delete(customer.id)
            print(f"   ✅ Deleted customer: {customer.name}")
        except Exception as e:
            print(f"   ❌ Failed to delete {customer.name}: {e}")
    
    # Archive all prices
    prices = client.v1.prices.list({"limit": 100})
    print(f"\n📦 Archiving {len(prices.data)} prices...")
    
    for price in prices.data:
        try:
            if not price.archived:
                client.v1.prices.update(price.id, {"archived": True})
                print(f"   ✅ Archived price: {price.nickname}")
        except Exception as e:
            print(f"   ❌ Failed to archive {price.nickname}: {e}")
    
    # Delete all products
    products = client.v1.products.list({"limit": 100})
    print(f"\n🏷️  Deleting {len(products.data)} products...")
    
    for product in products.data:
        try:
            client.v1.products.delete(product.id)
            print(f"   ✅ Deleted product: {product.name}")
        except Exception as e:
            print(f"   ❌ Failed to delete {product.name}: {e}")
    
    # Delete test clocks
    test_clocks = client.v1.test_helpers.test_clocks.list({"limit": 100})
    print(f"\n⏰ Deleting {len(test_clocks.data)} test clocks...")
    
    for clock in test_clocks.data:
        try:
            client.v1.test_helpers.test_clocks.delete(clock.id)
            print(f"   ✅ Deleted test clock: {clock.name}")
        except Exception as e:
            print(f"   ❌ Failed to delete test clock: {e}")
    
    print("\n✅ Cleanup complete! Your Stripe test environment is now clean.")

if __name__ == "__main__":
    cleanup_all_test_data()
