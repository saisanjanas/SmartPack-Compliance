import re


DATE_PATTERN = re.compile(
    r"\b(?:(?:0?[1-9]|[12]\d|3[01])[/-](?:0?[1-9]|1[0-2])[/-](?:\d{2}|\d{4})|(?:0?[1-9]|1[0-2])[/-]\d{4})\b"
)

WEIGHT_PATTERN = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:kg|g|gm|mg|ml|l|ltr)\b",
    re.IGNORECASE
)

MRP_PATTERN = re.compile(
    r"(?:â‚¹|Rs\.?\s*)?\d{1,6}(?:\.\d{1,2})?",
    re.IGNORECASE
)

STOP_INGREDIENT_HEADINGS = re.compile(
    r"\b(?:NUTRITION(?:AL)?\s+INFORMATION|"
    r"NUTRITION\s+FACTS|ALLERGEN(?:S)?|"
    r"STORAGE\s+INSTRUCTIONS|"
    r"MANUFACTURED\s+BY|MARKETED\s+BY|"
    r"MANUFACTURER|CUSTOMER\s+CARE|"
    r"FSSAI|BEST\s+BEFORE|"
    r"USE\s+BY|MRP)\b",
    re.IGNORECASE
)


def extract_product_information(ocr_result: dict) -> dict:
    """
    Extract product information from full-image and YOLO-crop OCR.

    Full-image OCR is retained as a fallback because the YOLO model
    is experimental. YOLO crop text is used as additional evidence.

    Original OCR text, confidence and bounding boxes are preserved.
    Uncertain fields are not guessed.
    """

    records = []

    def add_records(items, source="full_image", field_name=None,
                    yolo_confidence=None):
        for item in items or []:
            text = str(item.get("text", "")).strip()

            if not text:
                continue

            try:
                confidence = float(item.get("confidence", 0))
            except (TypeError, ValueError):
                confidence = 0.0

            records.append({
                "text": text,
                "confidence": confidence,
                "bounding_box": item.get("bounding_box"),
                "source": source,
                "yolo_field": field_name,
                "yolo_confidence": yolo_confidence
            })

    # Full-image OCR.
    add_records(ocr_result.get("extracted_text", []))

    # OCR text from YOLO-detected crops.
    detected_fields = ocr_result.get("detected_fields", [])

    for detection in detected_fields:
        add_records(
            detection.get("extracted_text", []),
            source="yolo_crop",
            field_name=str(detection.get("field_name", "")).upper(),
            yolo_confidence=detection.get("yolo_confidence")
        )

    def clean_labelled_value(text, label_pattern):
        match = re.search(
            label_pattern + r"\s*[:#-]?\s*(.+?)\s*$",
            text.strip(),
            re.IGNORECASE
        )
        return match.group(1).strip(" :,-.") if match else text.strip()

    def make_field(item):
        if item is None:
            return {
                "value": None,
                "confidence": None,
                "source_text": None,
                "review_required": True
            }

        return {
            "value": item["text"],
            "confidence": item["confidence"],
            "source_text": item["text"],
            "review_required": True
        }

    def make_combined_field(items):
        if not items:
            return {
                "value": None,
                "confidence": None,
                "source_text": None
            }

        combined_text = " ".join(item["text"] for item in items)
        average_confidence = sum(
            item["confidence"] for item in items
        ) / len(items)

        return {
            "value": combined_text,
            "confidence": average_confidence,
            "source_text": combined_text
        }

    def crop_records(field_name):
        return [
            item for item in records
            if item["source"] == "yolo_crop"
            and item["yolo_field"] == field_name
        ]

    def find_matching(items, pattern):
        for item in items:
            if re.search(pattern, item["text"], re.IGNORECASE):
                return item
        return None

    def find_nearby_value(label_pattern, value_pattern, window=10):
        for index, item in enumerate(records):
            if not re.search(
                label_pattern, item["text"], re.IGNORECASE
            ):
                continue

            # First check whether the value appears on the label line.
            if re.search(value_pattern, item["text"], re.IGNORECASE):
                return item

            for candidate in records[index + 1:index + window + 1]:
                if re.search(
                    value_pattern,
                    candidate["text"],
                    re.IGNORECASE
                ):
                    return candidate

        return None

    def find_value_in_crop(field_name, pattern):
        return find_matching(crop_records(field_name), pattern)

    # --------------------------------------------------
    # MRP
    # --------------------------------------------------

    mrp_item = None

    # Prefer a value found inside the MRP_BLOCK crop.
    mrp_item = find_value_in_crop("MRP_BLOCK", MRP_PATTERN.pattern)

    # Fall back to labelled full-image OCR.
    if mrp_item is None:
        for index, item in enumerate(records):
            if not re.search(r"\bMRP\b", item["text"], re.IGNORECASE):
                continue

            if re.search(MRP_PATTERN, item["text"]):
                mrp_item = item
                break

            for candidate in records[index + 1:index + 16]:
                text = candidate["text"].strip()

                if re.search(r"\bper\b", text, re.IGNORECASE):
                    continue

                if re.fullmatch(
                    r"(?:â‚¹|Rs\.?\s*)?\d{1,6}(?:\.\d{1,2})?",
                    text,
                    re.IGNORECASE
                ):
                    mrp_item = candidate
                    break

            if mrp_item is not None:
                break

    if mrp_item is not None:
        mrp_value = MRP_PATTERN.search(mrp_item["text"])
        if mrp_value:
            mrp_field = make_field(mrp_item)
            mrp_field["value"] = mrp_value.group(0).strip()
        else:
            mrp_field = make_field(mrp_item)
    else:
        mrp_field = make_field(None)

    # --------------------------------------------------
    # NET QUANTITY / WEIGHT
    # --------------------------------------------------

    weight_item = find_value_in_crop(
        "NET_QUANTITY", WEIGHT_PATTERN.pattern
    )

    if weight_item is None:
        weight_item = find_nearby_value(
            r"\b(?:NET\s*(?:WEIGHT|QTY|QUANTITY)|"
            r"NET\s*CONTENTS)\b",
            WEIGHT_PATTERN.pattern
        )

    weight_field = make_field(weight_item)

    if weight_item is not None:
        weight_value = WEIGHT_PATTERN.search(weight_item["text"])
        if weight_value:
            weight_field["value"] = weight_value.group(0).strip()

    # --------------------------------------------------
    # PACKING DATE
    # --------------------------------------------------

    packing_date_item = find_nearby_value(
        r"\b(?:PKD|PACKED\s*ON|PACKING\s*DATE|"
        r"DATE\s*OF\s*PACKING)\b",
        DATE_PATTERN.pattern
    )

    packing_date_field = make_field(packing_date_item)

    if packing_date_item is not None:
        packing_date_value = DATE_PATTERN.search(packing_date_item["text"])
        if packing_date_value:
            packing_date_field["value"] = packing_date_value.group(0)

    # --------------------------------------------------
    # MANUFACTURING DATE
    # --------------------------------------------------

    manufacturing_date_item = find_value_in_crop(
        "MANUFACTURING_DATE", DATE_PATTERN.pattern
    )

    if manufacturing_date_item is None:
        manufacturing_date_item = find_nearby_value(
            r"\b(?:MFG\.?\s*(?:DATE)?|MFD\.?\s*(?:DATE)?|"
            r"MANUFACTURED\s*ON|"
            r"MANUFACTURING\s*DATE|"
            r"DATE\s*OF\s*MANUFACTURE)\b",
            DATE_PATTERN.pattern
        )

    manufacturing_date_field = make_field(manufacturing_date_item)

    if manufacturing_date_item is not None:
        manufacturing_date_value = DATE_PATTERN.search(
            manufacturing_date_item["text"]
        )
        if manufacturing_date_value:
            manufacturing_date_field["value"] = (
                manufacturing_date_value.group(0)
            )

    # --------------------------------------------------
    # EXPIRY / USE-BY DATE
    # --------------------------------------------------

    expiry_date_item = find_value_in_crop(
        "EXPIRY_DATE", DATE_PATTERN.pattern
    )

    if expiry_date_item is None:
        expiry_date_item = find_nearby_value(
            r"\b(?:USE\s*BY|US[EC]\s*BEFORE|EXPIRY|EXPIRES?\s*ON|"
            r"BEST\s*BEFORE|BBE)\b",
            DATE_PATTERN.pattern
        )

    # --------------------------------------------------
    expiry_date_field = make_field(expiry_date_item)

    if expiry_date_item is not None:
        expiry_date_value = DATE_PATTERN.search(expiry_date_item["text"])
        if expiry_date_value:
            expiry_date_field["value"] = expiry_date_value.group(0)

    # BATCH / LOT NUMBER
    # --------------------------------------------------

    batch_item = None

    for index, item in enumerate(records):
        if not re.search(
            r"\b(?:LOT\s*(?:NO\.?|NUMBER)?|"
            r"BATCH\s*(?:NO\.?|NUMBER)?)\b",
            item["text"],
            re.IGNORECASE
        ):
            continue

        # Check same line after removing the label.
        remainder = re.sub(
            r"^(?:LOT|BATCH)\s*(?:NO\.?|NUMBER)?\s*[:#-]?\s*",
            "",
            item["text"],
            flags=re.IGNORECASE
        ).strip()

        if re.fullmatch(r"[A-Z0-9/-]{4,}", remainder, re.IGNORECASE):
            batch_item = {
                **item,
                "value_text": remainder
            }
            break

        for candidate in records[index + 1:index + 6]:
            value = candidate["text"].strip()

            if re.fullmatch(
                r"[A-Z0-9/-]{4,}", value, re.IGNORECASE
            ):
                batch_item = candidate
                break

        if batch_item is not None:
            break

    # --------------------------------------------------
       # --------------------------------------------------
    # GENERIC PRODUCT NAME
    # --------------------------------------------------

    generic_name_item = find_matching(
        crop_records("GENERIC_NAME"),
        r"\S"
    )

    if generic_name_item is None:
        generic_name_item = find_nearby_value(
            r"\b(?:GENERIC\s+NAME|COMMON\s+NAME|PRODUCT\s+TYPE)\b",
            r"[A-Z][A-Z0-9\s,&()/.-]{2,}",
            window=3
        )

    generic_name_field = make_field(generic_name_item)

    if generic_name_item is not None and generic_name_field["value"]:
        generic_name_field["value"] = re.sub(
            r"^\s*(?:GENERIC\s+NAME|COMMON\s+NAME|PRODUCT\s+TYPE)\s*[:#-]?\s*",
            "",
            generic_name_field["value"],
            flags=re.IGNORECASE
        ).strip(" :,-.")

    if generic_name_item is not None:
        generic_name_field["status"] = "needs_manual_review"
    else:
        generic_name_field["status"] = "not_detected"

    generic_name_field["review_required"] = True

    # --------------------------------------------------
    # MANUFACTURER / MARKETER
    # --------------------------------------------------

    manufacturer_item = find_matching(
        crop_records("MANUFACTURER_DETAILS"),
        r"\S"
    )

    if manufacturer_item is None:
        for item in records:
            if re.search(
                r"\b(?:MANUFACTURED\s*BY|MARKETED\s*BY|IMPORTED\s*BY|MANUFACTURED\s*(?:&|AND)\s*PACKED\s*BY)\b",
                item["text"],
                re.IGNORECASE
            ):
                manufacturer_item = item
                break
    # --------------------------------------------------
    manufacturer_field = make_field(manufacturer_item)

    if manufacturer_item is not None:
        manufacturer_field["value"] = re.sub(
            r"^\s*(?:MANUFACTURED\s*BY|MARKETED\s*BY|IMPORTED\s*BY|"
            r"MANUFACTURED\s*(?:&|AND)\s*PACKED\s*BY)\s*[:#-]?\s*",
            "",
            manufacturer_field["value"],
            flags=re.IGNORECASE
        ).strip(" :,-.")

    # CONSUMER / CUSTOMER CARE DETAILS
    # --------------------------------------------------

    consumer_care_items = []

    care_pattern = re.compile(
        r"\b(?:CONSUMER\s*CARE|CUSTOMER\s*CARE|"
        r"CUSTOMER\s*SERVICE|CONSUMER\s*HELPLINE)\b",
        re.IGNORECASE
    )

    contact_pattern = re.compile(
        r"\b(?:TOLL[- ]?FREE|HELPLINE|PHONE|MOBILE|"
        r"CONTACT|EMAIL|E-MAIL|WRITE\s+TO|CALL)\b|"
        r"@|(?:\+?91[\s-]?)?[6-9]\d{9}",
        re.IGNORECASE
    )

    # Prefer YOLO consumer-care crops when available.
    consumer_care_crop = crop_records("CONSUMER_CARE")

    for item in consumer_care_crop:
        if care_pattern.search(item["text"]) or contact_pattern.search(item["text"]):
            consumer_care_items.append(item)

    # Also inspect full-image OCR around a consumer-care heading.
    if not consumer_care_items:
        for index, item in enumerate(records):
            if item["source"] != "full_image":
                continue

            if not care_pattern.search(item["text"]):
                continue

            for candidate in records[index:index + 7]:
                if candidate["source"] != "full_image":
                    continue

                if (
                    care_pattern.search(candidate["text"])
                    or contact_pattern.search(candidate["text"])
                ):
                    consumer_care_items.append(candidate)

            break

    consumer_care_field = make_combined_field(consumer_care_items)

    if consumer_care_field.get("value"):
        consumer_care_field["value"] = re.sub(
            r"^\s*(?:CONSUMER\s*CARE|CUSTOMER\s*CARE|"
            r"CUSTOMER\s*SERVICE|CONSUMER\s*HELPLINE)\s*[:#-]?\s*",
            "",
            consumer_care_field["value"],
            flags=re.IGNORECASE
        ).strip()

    consumer_care_field["recognized_lines"] = [
        {
            "text": item["text"],
            "confidence": item["confidence"],
            "bounding_box": item["bounding_box"]
        }
        for item in consumer_care_items
    ]

    consumer_care_field["status"] = (
        "needs_manual_review"
        if consumer_care_items
        else "not_detected"
    )
    consumer_care_field["review_required"] = True

    # --------------------------------------------------
    # COUNTRY OF ORIGIN
    # --------------------------------------------------

    origin_item = None

    origin_pattern = (
        r"\b(?:COUNTRY\s+OF\s+ORIGIN|MADE\s+IN|PRODUCT\s+OF|"
        r"COUNTRY\s+OF\s+MANUFACTURE|ORIGIN)\b"
    )

    # Prefer the dedicated YOLO crop.
    origin_item = find_matching(
        crop_records("COUNTRY_OF_ORIGIN"),
        origin_pattern
    )

    # Fall back to explicitly labelled full-image OCR.
    if origin_item is None:
        origin_item = find_matching(
            [
                item for item in records
                if item["source"] == "full_image"
            ],
            origin_pattern
        )

    origin_field = make_field(origin_item)

    if origin_item is not None:
        origin_value_match = re.search(
            r"\b(?:COUNTRY\s+OF\s+ORIGIN|COUNTRY\s+OF\s+MANUFACTURE|"
            r"MADE\s+IN|PRODUCT\s+OF|ORIGIN)\s*[:#-]?\s*(.+?)\s*$",
            origin_item["text"].strip(),
            re.IGNORECASE
        )

        if origin_value_match:
            origin_field["value"] = origin_value_match.group(1).strip(
                " :,-."
            )

    if origin_item is not None:
        origin_field["status"] = "needs_manual_review"
    else:
        origin_field["status"] = "not_detected"

    origin_field["review_required"] = True

    # --------------------------------------------------
    # INGREDIENTS
    # --------------------------------------------------

    ingredients_items = []
    heading_item = None

    for item in records:
        if re.fullmatch(
            r"INGREDIENTS?\s*:?",
            item["text"].strip(),
            re.IGNORECASE
        ):
            heading_item = item
            break

    if heading_item and heading_item.get("bounding_box"):
        heading_box = heading_item["bounding_box"]

        try:
            heading_left = float(heading_box[0])
            heading_bottom = float(heading_box[3])
        except (TypeError, ValueError, IndexError):
            heading_left = None
            heading_bottom = None

        if heading_left is not None and heading_bottom is not None:
            candidates = []
            ingredients_column_right = heading_left + 260

            for item in records:
                if item["source"] != "full_image":
                    continue

                box = item.get("bounding_box")

                if not box or len(box) < 4:
                    continue

                try:
                    x1, y1, x2, y2 = map(float, box)
                except (TypeError, ValueError):
                    continue

                if y1 <= heading_bottom:
                    continue

                if y1 - heading_bottom > 300:
                    continue

                if x1 >= ingredients_column_right:
                    continue

                if STOP_INGREDIENT_HEADINGS.search(item["text"]):
                    continue

                candidates.append(item)

            candidates.sort(
                key=lambda item: (
                    item["bounding_box"][1],
                    item["bounding_box"][0]
                )
            )

            ingredients_items = []

            for candidate in candidates:
                ingredients_items.append(candidate)

                if re.search(r"[.!?]\s*$", candidate["text"].strip()):
                    break

    ingredients_field = make_combined_field(ingredients_items)

    ingredients_field["recognized_lines"] = [
        {
            "text": item["text"],
            "confidence": item["confidence"],
            "bounding_box": item["bounding_box"]
        }
        for item in ingredients_items
    ]

    ingredients_field["status"] = (
        "needs_manual_review"
        if ingredients_items
        else "not_detected"
    )
    ingredients_field["review_required"] = True

    # --------------------------------------------------
    # FINAL STRUCTURED OUTPUT
    # --------------------------------------------------

    return {
        "mrp": mrp_field,
        "net_weight": weight_field,
        "packing_date": packing_date_field,
        "manufacturing_date": manufacturing_date_field,
        "expiry_or_use_by_date": expiry_date_field,
        "batch_or_lot_number": (
            {
                **make_field(batch_item),
                "value": batch_item.get("value_text", batch_item["text"])
            }
            if batch_item is not None
            else make_field(None)
        ),
        "manufacturer_or_marketer": manufacturer_field,
        "consumer_care_details": consumer_care_field,
        "country_of_origin": origin_field,
        "brand_name": make_field(None),
        "product_name": make_field(None),
        "nutrition_information": make_field(None),
        "unit_sale_price": make_field(None),
        "generic_product_name": generic_name_field,
        "ingredients": ingredients_field,
        "raw_ocr_lines": records,
        "review_required": True
    }
