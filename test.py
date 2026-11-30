print("Hello Python", "", "", sep=",")


def order(item, *, size="M", quantity=1):
    print(f"주문: {item}, 사이즈={size}, 수량={quantity}")

def order2(*item, size="M", quantity=1):
    print(f"주문: {item}, 사이즈={size}, 수량={quantity}")

order("피자", size="L", quantity=2)  # ✅ 정상
# order("피자", "L", 2)  # ❌ 오류

order2("피자", "스파게티", size="L", quantity=20)