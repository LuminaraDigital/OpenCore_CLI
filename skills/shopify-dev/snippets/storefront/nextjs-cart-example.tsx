"use client";

import { useState } from "react";
import { storefrontFetch } from "./storefront_client";

const CART_CREATE = `
  mutation CartCreate($lines: [CartLineInput!]!) {
    cartCreate(input: { lines: $lines }) {
      cart { id checkoutUrl }
      userErrors { message }
    }
  }
`;

type CartCreateData = {
  cartCreate: {
    cart: { id: string; checkoutUrl: string } | null;
    userErrors: { message: string }[];
  };
};

export function AddToCartButton({ variantId }: { variantId: string }) {
  const [loading, setLoading] = useState(false);

  const handleClick = async () => {
    setLoading(true);
    try {
      const data = await storefrontFetch<CartCreateData>(CART_CREATE, {
        lines: [{ merchandiseId: variantId, quantity: 1 }],
      });
      const cart = data.cartCreate.cart;
      if (!cart) throw new Error(data.cartCreate.userErrors[0]?.message);
      window.location.href = cart.checkoutUrl;
    } finally {
      setLoading(false);
    }
  };

  return (
    <button type="button" onClick={() => void handleClick()} disabled={loading}>
      {loading ? "Adding…" : "Buy now"}
    </button>
  );
}
