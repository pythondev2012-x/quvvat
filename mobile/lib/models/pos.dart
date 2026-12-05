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
    required this.id,
    required this.barcode,
    required this.name,
    required this.price,
    required this.count,
    required this.total,
  });

  final int? id;
  final String barcode;
  final String name;
  final double price;
  final int count;
  final double total;

  factory PosSaleItem.fromJson(Map<String, dynamic> json) {
    return PosSaleItem(
      id: json['id'] == null ? null : asInt(json['id']),
      barcode: asString(json['barcode']),
      name: asString(json['name']),
      price: asDouble(json['price']),
      count: asInt(json['count']),
      total: asDouble(json['total']),
    );
  }
}

class PosItemReceipt {
  const PosItemReceipt({
    required this.itemId,
    required this.itemIndex,
    required this.totalItems,
    required this.name,
    required this.barcode,
    required this.count,
    required this.total,
    required this.totalDisplay,
    required this.receiptUrl,
  });

  final int itemId;
  final int itemIndex;
  final int totalItems;
  final String name;
  final String barcode;
  final int count;
  final double total;
  final String totalDisplay;
  final String? receiptUrl;

  factory PosItemReceipt.fromJson(Map<String, dynamic> json) {
    return PosItemReceipt(
      itemId: asInt(json['item_id']),
      itemIndex: asInt(json['item_index'], 1),
      totalItems: asInt(json['total_items'], 1),
      name: asString(json['name']),
      barcode: asString(json['barcode']),
      count: asInt(json['count']),
      total: asDouble(json['total']),
      totalDisplay: asString(json['total_display']),
      receiptUrl:
          json['receipt_url'] == null ? null : asString(json['receipt_url']),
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
    this.receiptUrl,
    this.allItemReceiptsUrl,
    this.itemReceipts = const [],
  });

  final String code;
  final String sellerName;
  final String paymentLabel;
  final double total;
  final List<PosSaleItem> items;
  final String? createdAt;
  final String? receiptUrl;
  final String? allItemReceiptsUrl;
  final List<PosItemReceipt> itemReceipts;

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
      receiptUrl:
          json['receipt_url'] == null ? null : asString(json['receipt_url']),
      allItemReceiptsUrl: json['all_item_receipts_url'] == null
          ? null
          : asString(json['all_item_receipts_url']),
      itemReceipts: asList(json['item_receipts'])
          .map((item) => PosItemReceipt.fromJson(asMap(item)))
          .toList(),
    );
  }
}
