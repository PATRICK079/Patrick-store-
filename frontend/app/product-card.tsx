import Image from "next/image";
import Link from "next/link";

export type Product = {
  id: number;
  name: string;
  price: string;
  quantity: number;
  category: string;
  image_path: string | null;
};

export const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

export function ProductCard({ product }: { product: Product }) {
  const inStock = product.quantity > 0;

  return (
    <li className="product-card">
      <Link href={`/products/${product.id}`} className="product-card-link">
        <div className="product-image">
          {product.image_path && <Image src={product.image_path} alt="" width={320} height={320} unoptimized />}
        </div>
        <div className="product-details">
          <p className="category">{product.category}</p>
          <h3>{product.name}</h3>
          <div className="product-meta">
            <p className="price">{money.format(Number(product.price))}</p>
            <p className={inStock ? "stock" : "stock sold-out"}>{inStock ? "In stock" : "Sold out"}</p>
          </div>
        </div>
      </Link>
    </li>
  );
}
