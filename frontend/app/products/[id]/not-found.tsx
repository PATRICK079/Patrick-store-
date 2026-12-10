import Link from "next/link";

export default function ProductNotFound() {
  return (
    <main className="container product-page">
      <h1>Product not found</h1>
      <Link className="back-link" href="/#catalog">Back to products</Link>
    </main>
  );
}
