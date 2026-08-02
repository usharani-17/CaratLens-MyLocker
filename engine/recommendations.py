"""
Recommendation Engine (rule-based v1)
--------------------------------------
Analyzes a customer's existing MyLocker collection — categories owned,
piece count, purity mix, and purchase history — to generate personalized,
clearly-labelled suggestions. No external calls; deterministic rules only,
so it's easy to demo and reason about.
"""

from collections import Counter

CATEGORY_COMPLEMENTS = {
    'Necklace': ['Earrings', 'Bracelet'],
    'Ring': ['Bracelet', 'Earrings'],
    'Bangle': ['Necklace', 'Ring'],
    'Bracelet': ['Necklace', 'Ring'],
    'Earrings': ['Necklace', 'Bangle'],
    'Other': ['Necklace', 'Ring'],
}

ALL_CATEGORIES = ['Necklace', 'Ring', 'Earrings', 'Bangle', 'Bracelet', 'Other']


def generate_recommendations(customer):
    items = list(customer.jewellery_items)

    if not items:
        return [{
            'title': 'Your MyLocker journey begins soon',
            'message': "Once your first CaratLane purchase is recorded, we'll start "
                       "personalizing recommendations based on your collection.",
            'tag': 'Getting Started'
        }]

    recs = []
    categories_owned = Counter(item.category for item in items)
    owned_set = set(categories_owned.keys())

    # 1. Complement the most-owned category
    top_category, _ = categories_owned.most_common(1)[0]
    complements = CATEGORY_COMPLEMENTS.get(top_category, [])
    missing_complements = [c for c in complements if c not in owned_set]
    if missing_complements:
        suggestion = missing_complements[0]
        recs.append({
            'title': f'Complete your {top_category.lower()} collection',
            'message': f"You already own {categories_owned[top_category]} {top_category.lower()}"
                       f"{'s' if categories_owned[top_category] > 1 else ''} in your MyLocker. "
                       f"A {suggestion.lower()} would pair beautifully with your existing style.",
            'tag': 'Complements Your Collection'
        })

    # 2. Traditional vs contemporary balance
    traditional_purities = {'22K', '24K'}
    traditional_count = sum(1 for i in items if i.purity in traditional_purities)
    if traditional_count >= 2 and traditional_count == len(items):
        recs.append({
            'title': 'Explore contemporary designs',
            'message': "Your collection leans classic and traditional. Contemporary, "
                       "lighter-weight pieces could offer everyday versatility alongside "
                       "your existing portfolio.",
            'tag': 'Style Insight'
        })

    # 3. Portfolio value milestone
    total_value = customer.portfolio_current_value
    if total_value >= 200000:
        recs.append({
            'title': 'Your portfolio has reached a premium tier',
            'message': f"With an estimated portfolio value of ₹{total_value:,.0f}, you may be "
                       f"interested in exploring our investment-grade and heritage collections.",
            'tag': 'Portfolio Milestone'
        })

    # 4. Category diversity nudge
    unexplored = [c for c in ALL_CATEGORIES if c not in owned_set]
    if len(items) >= 2 and unexplored:
        recs.append({
            'title': f'Discover {unexplored[0].lower()}s',
            'message': f"Based on your existing collection, you haven't yet explored "
                       f"{unexplored[0].lower()}s. Curated styles are available that "
                       f"complement what you already own.",
            'tag': 'Personalized Suggestion'
        })

    if not recs:
        recs.append({
            'title': 'Curated for you',
            'message': "We're continuously learning your style from your MyLocker collection. "
                       "Check back soon for fresh, personalized suggestions.",
            'tag': 'Personalized Suggestion'
        })

    return recs
