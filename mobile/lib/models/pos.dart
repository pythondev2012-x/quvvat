import '../utils/parsers.dart';

class PosProduct {
  const PosProduct({
    required this.id,
    required this.code,
    required this.barcode,
    required this.name,
    required this.image,
    required this.categoryName,
    required this.price,
    required this.discountPrice,
    required this.discountStatus,
    required this.finalPrice,
    required this.count,
  });

  final int id;
  final String code;
  final String barcode;
  final String name;
  final String? image;
  final String categoryName;
  final double price;
  final double? discountPrice;
  final bool discountStatus;
  final double finalPrice;
  final int count;

  bool get hasDiscount => discountStatus && discountPrice != null;

  factory PosProduct.fromJson(Map<String, dynamic> json) {
    final price = asDouble(json['price']);
    final discount = json['discount_price'] == null
        ? null
        : asDouble(json['discount_price']);
    return PosProduct(
      id: asInt(json['id']),
      code: asString(json['code']),
      barcode: asString(json['barcode']),
      name: asString(json['display_name'], asString(json['name'])),
      image: json['image'] == null ? null : asString(json['image']),
      categoryName: asString(json['category_name']),
      price: price,
      discountPrice: discount,
      discountStatus: asBool(json['discount_status']),
      finalPrice: asDouble(json['final_price'], price),
      count: asInt(json['count']),
    );
  }
}

class CartLine {
  CartLine({required this.product, required this.count});

  final PosProduct product;
  int count;

  double get total => product.finalPrice * count;
}

class PosSaleItem {
  const PosSaleItem({
    required this.barcode,
    required this.name,
    required this.price,
    required this.count,
    required this.total,
  });

  final String barcode;
  final String name;
  final double price;
  final int count;
  final double total;

  factory PosSaleItem.fromJson(Map<String, dynamic> json) {
    return PosSaleItem(
      barcode: asString(json['barcode']),
      name: asString(json['name']),
      price: asDouble(json['price']),
      count: asInt(json['count']),
      total: asDouble(json['total']),
    );
  }
}

class PosSale {
  const PosSale({
    required this.code,
    required this.sellerName,
    required this.paymentLabel,
    required this.total,
    required this.items,
    required this.createdAt,
  });

  final String code;
  final String sellerName;
  final String paymentLabel;
  final double total;
  final List<PosSaleItem> items;
  final String? createdAt;

  factory PosSale.fromJson(Map<String, dynamic> json) {
    return PosSale(
      code: asString(json['code']),
      sellerName: asString(json['seller_name']),
      paymentLabel: asString(json['payment_label']),
      total: asDouble(json['total']),
      items: asList(json['items'])
          .map((item) => PosSaleItem.fromJson(asMap(item)))
          .toList(),
      createdAt:
          json['created_at'] == null ? null : asString(json['created_at']),
    );
  }
}
