/// On-device masking of personal data (spec 15.1). Runs BEFORE any text leaves the phone.
///
/// Rules, in this order:
/// 1. lines about balances/limits/account numbers are replaced as a whole  -> [BALANCE]
/// 2. names after "Sayın", "Ad Soyad", "Kart Sahibi", "Müşteri"            -> [NAME]
/// 3. e-mail addresses                                                      -> [EMAIL]
/// 4. IBAN (TR + 24 digits, also partly starred)                            -> [IBAN]
/// 5. card numbers (13-19 digits passing Luhn, and partly starred forms)    -> [CARD]
/// 6. TCKN (11 digits passing the official checksum; next to its label also
///    a misread one: a wrong, lost or letter-like digit)                    -> [TCKN]
/// 7. Turkish phone numbers (+90 / 0090 / 0xxx / 5xx)                       -> [PHONE]
///
/// Rules 4-7 also accept one OCR error inside the number (D-022): a letter O is read as 0 and one
/// stray space inside a digit group is ignored; the check digits must still be right. A Turkish
/// product barcode (EAN-13, 869...) is never taken for a card number (D-023).
///
/// The masker is deliberately biased towards masking: a wrongly masked number costs a little
/// readability, a missed one leaks personal data. Receipt totals, dates and times are left
/// alone (they never match the patterns above).
///
/// With `bank: true` (bank screenshots, P08) a few more rules run, because those screens carry
/// more personal data than a receipt: the card holder's name printed next to the card number on
/// a POS slip, the other party's name in FAST/EFT/havale lines, statement and card totals
/// ("Ekstre Toplamı", "Genel Toplam"...), account headers ("101- 69 ... TL"), "Hes.No" /
/// "Tes.No" numbers and partly hidden cards that still show their first four digits. They are
/// not applied to receipts, where "GENEL TOPLAM" is the amount that is needed.
///
/// Only COUNTS per type are returned besides the text (for metrics). The text that goes in is
/// never stored or logged by this class.
library;

enum PiiType {
  iban('[IBAN]'),
  card('[CARD]'),
  tckn('[TCKN]'),
  phone('[PHONE]'),
  email('[EMAIL]'),
  balance('[BALANCE]'),
  name('[NAME]');

  const PiiType(this.token);

  /// The text that replaces the personal data.
  final String token;
}

class MaskResult {
  const MaskResult(this.text, this.counts);

  /// The masked text. Safe to send to the backend.
  final String text;

  /// How many items of each type were masked (types with zero are absent).
  final Map<PiiType, int> counts;

  int get total => counts.values.fold(0, (sum, count) => sum + count);
}

/// What a label at the end of a line says about the number that may open the next line.
enum _PendingId { none, tckn, tcknOrTaxNumber }

class PiiMasker {
  const PiiMasker();

  MaskResult mask(String input, {bool bank = false}) {
    final counts = <PiiType, int>{};
    void count(PiiType type) => counts[type] = (counts[type] ?? 0) + 1;

    final lines = input
        .replaceAll('\r\n', '\n')
        .replaceAll('\r', '\n')
        .split('\n');
    final masked = <String>[];
    var maskNextLine = false; // a name label stood alone on the previous line
    var idOnNextLine = _PendingId.none; // a TCKN label ended the previous line
    final nameLines = bank ? _slipNameLines(lines) : const <int>{};

    for (var index = 0; index < lines.length; index++) {
      final line = lines[index];
      final folded = foldForMatching(line);
      final idExpected = idOnNextLine;
      if (line.trim().isNotEmpty) idOnNextLine = _pendingId(folded);

      // 1. Balance / limit / account-number lines go away completely.
      if (_balanceLine.hasMatch(folded) ||
          (bank && _bankBalanceLine.hasMatch(folded))) {
        masked.add(PiiType.balance.token);
        count(PiiType.balance);
        maskNextLine = false;
        continue;
      }

      // 2. Names.
      if (nameLines.contains(index)) {
        masked.add(PiiType.name.token);
        count(PiiType.name);
        maskNextLine = false;
        continue;
      }
      if (maskNextLine && line.trim().isNotEmpty) {
        masked.add(PiiType.name.token);
        count(PiiType.name);
        maskNextLine = false;
        continue;
      }
      var current = line;
      final label = _nameLabel.firstMatch(folded);
      if (label != null) {
        final labelEnd = label.end;
        final remainderFolded = folded.substring(labelEnd);
        final remainder = _stripSeparators(remainderFolded);
        if (remainder.isEmpty) {
          maskNextLine = true; // the name is on the next line
        } else if (!_notAName.hasMatch(remainder)) {
          final separatorLength =
              remainderFolded.length -
              remainderFolded.replaceFirst(_leadingSeparators, '').length;
          final keep = line.substring(0, labelEnd + separatorLength);
          current =
              '$keep${separatorLength == 0 ? ' ' : ''}${PiiType.name.token}';
          count(PiiType.name);
          masked.add(current);
          continue;
        }
      }

      // The other party of a FAST / EFT / havale transfer.
      if (bank) {
        final transfer = _transferParty.firstMatch(current);
        if (transfer != null && transfer.group(1)!.trim().isNotEmpty) {
          current =
              '${PiiType.name.token} ${current.substring(transfer.end - transfer.group(2)!.length)}';
          count(PiiType.name);
        }
        current = _replace(current, _bankAccountNumber, PiiType.balance, count);
      }

      // A TCKN next to its label, before the exact patterns: OCR may have misread it.
      current = _maskLabelledTckn(current, idExpected, count);

      // 3-7. Inline patterns, most specific first.
      current = _replace(current, _email, PiiType.email, count);
      current = _replace(
        current,
        _iban,
        PiiType.iban,
        count,
        accept: _hasEnoughDigits,
      );
      current = _replace(current, _phoneInternational, PiiType.phone, count);
      current = _replace(
        current,
        _cardPartial,
        PiiType.card,
        count,
        accept: _hasHiddenDigits,
      );
      current = _replace(
        current,
        _cardNumber,
        PiiType.card,
        count,
        accept: (match, before) =>
            !_startsWithBarcode(match) &&
            _hasEnoughDigits(match, before) &&
            _isLuhnCard(_zeroForO(match), before),
      );
      // A stray space next to a separator: "4012-8888- 8888-1881" (D-022).
      current = _replace(
        current,
        _noisyIban,
        PiiType.iban,
        count,
        accept: (match, before) =>
            _hasOneDoubleGap(match) && _hasEnoughDigits(match, before),
      );
      current = _replace(
        current,
        _noisyCard,
        PiiType.card,
        count,
        accept: (match, before) =>
            _hasOneDoubleGap(match) &&
            _hasEnoughDigits(match, before) &&
            _isLuhnCard(_zeroForO(match), before),
      );
      if (bank) {
        // "9792 ******", "5170*******3717": the first digits of the card are still visible.
        current = _replace(current, _cardFirstDigits, PiiType.card, count);
      }
      current = _replace(
        current,
        _tckn,
        PiiType.tckn,
        count,
        accept: _isValidTckn,
      );

      // A TCKN or a phone number with one OCR error (D-022). Before the exact phone rule, which
      // would match only the part after the misread digit and leave the rest.
      current = _replace(
        current,
        _noisyTckn,
        PiiType.tckn,
        count,
        accept: (match, before) =>
            ' '.allMatches(match).length <= 1 &&
            _isValidTckn(_zeroForO(match).replaceAll(' ', ''), before),
      );
      current = _replace(
        current,
        _noisyPhone,
        PiiType.phone,
        count,
        accept: (match, before) =>
            _isPhoneWithOneError(match) && _notATaxNumber(match, before),
      );
      current = _replace(
        current,
        _phoneLocal,
        PiiType.phone,
        count,
        accept: _notATaxNumber,
      );
      masked.add(current);
    }

    return MaskResult(masked.join('\n'), Map.unmodifiable(counts));
  }

  // ---- text helpers ------------------------------------------------------------------------

  /// Lower-case, ASCII-like copy of [text] with the SAME length, used only to find keywords:
  /// "Kullanılabilir", "KULLANILABİLİR" and "Kullanilabilir" (OCR dropped the dots) all
  /// become "kullanilabilir". (Dart's own toLowerCase would turn İ into two characters.)
  static String foldForMatching(String text) {
    final out = StringBuffer();
    for (final unit in text.codeUnits) {
      final char = String.fromCharCode(unit);
      out.write(switch (char) {
        'İ' || 'I' || 'ı' || 'i' => 'i',
        'Ş' || 'ş' => 's',
        'Ğ' || 'ğ' => 'g',
        'Ü' || 'ü' => 'u',
        'Ö' || 'ö' => 'o',
        'Ç' || 'ç' => 'c',
        _ => char.toLowerCase(),
      });
    }
    return out.toString();
  }

  static final _leadingSeparators = RegExp(r'^[\s:;\-–.,]+');

  static String _stripSeparators(String text) =>
      text.replaceFirst(_leadingSeparators, '').trim();

  static String _replace(
    String text,
    RegExp pattern,
    PiiType type,
    void Function(PiiType) count, {
    bool Function(String match, String before)? accept,
  }) {
    return text.replaceAllMapped(pattern, (match) {
      final found = match.group(0)!;
      if (accept != null && !accept(found, text.substring(0, match.start))) {
        return found;
      }
      count(type);
      return type.token;
    });
  }

  // ---- a TCKN next to its label ------------------------------------------------------------

  /// Masks the number after "TCKN", "T.C. Kimlik No", "TC No"... even when it is not a valid
  /// TCKN any more: OCR reads a digit as a letter ("G" for 6), loses one or adds a space. The
  /// exact rule (11 digits and the checksum) stays for numbers without a label.
  ///
  /// [expected]: what a label at the end of the previous line says about the start of this one.
  static String _maskLabelledTckn(
    String text,
    _PendingId expected,
    void Function(PiiType) count,
  ) {
    final folded = foldForMatching(text);
    final out = StringBuffer();
    var copied = 0;
    void maskRange(int start, int end) {
      out
        ..write(text.substring(copied, start))
        ..write(PiiType.tckn.token);
      copied = end;
      count(PiiType.tckn);
    }

    if (expected != _PendingId.none) {
      final start = folded.length - folded.trimLeft().length;
      // At most 12: a 13-digit number opening the next line is a product barcode.
      final end = _misreadIdEnd(folded, start, minLength: 9, maxLength: 12);
      if (end != null &&
          !(expected == _PendingId.tcknOrTaxNumber &&
              _tenDigits.hasMatch(folded.substring(start, end)))) {
        maskRange(start, end);
      }
    }
    for (final label in _tcknLabel.allMatches(folded)) {
      if (label.start < copied) continue;
      final kind = _labelKind(folded, label);
      if (kind == _PendingId.none) continue;
      final end = _misreadIdEnd(folded, label.end, minLength: 7);
      if (end == null) continue;
      if (kind == _PendingId.tcknOrTaxNumber &&
          _tenDigits.hasMatch(folded.substring(label.end, end))) {
        continue;
      }
      maskRange(label.end, end);
    }
    out.write(text.substring(copied));
    return out.toString();
  }

  /// "VKN/TCKN: 1234567890" is the seller's tax number (public, needed to recognise the merchant)
  /// unless the line speaks of the customer; "Vergi Kimlik No" is never a TCKN.
  static _PendingId _labelKind(String folded, RegExpMatch label) {
    final before = folded.substring(0, label.start);
    if (_taxWordBefore.hasMatch(before)) return _PendingId.none;
    final withVkn =
        _vknBefore.hasMatch(before) || label.group(0)!.contains('vkn');
    return withVkn && !_customerBefore.hasMatch(before)
        ? _PendingId.tcknOrTaxNumber
        : _PendingId.tckn;
  }

  /// A label with nothing after it: its number may be on the next line.
  static _PendingId _pendingId(String folded) {
    for (final label in _tcknLabel.allMatches(folded)) {
      if (label.end == folded.length) return _labelKind(folded, label);
    }
    return _PendingId.none;
  }

  /// Where a (possibly misread) ID number that begins at [start] ends, or null when there is no
  /// such number: mostly digits, up to 11 characters plus extra digits. A space may be inside it.
  static int? _misreadIdEnd(
    String folded,
    int start, {
    required int minLength,
    int maxLength = 13,
  }) {
    var length = 0;
    var digits = 0;
    var end = start;
    var lastDigitEnd = start;
    while (end < folded.length) {
      final char = folded[end];
      if (_digit.hasMatch(char)) {
        digits++;
        length++;
        lastDigitEnd = end + 1;
      } else if (length < 11 && _digitLike.hasMatch(char)) {
        length++;
      } else if (char == ' ') {
        // Only a group that completes the number; never a date, a time or an amount.
        final group = _digitGroup.matchAsPrefix(folded, end + 1);
        if (group == null || length + group.group(0)!.length > 12) break;
      } else {
        break;
      }
      end++;
    }
    // A word glued to the number ("...901NIHAI") is not part of it; a lone letter may be a digit.
    if (end - lastDigitEnd > 2) {
      length -= end - lastDigitEnd;
      end = lastDigitEnd;
    }
    final enough = digits >= 6 && length >= minLength && digits * 2 >= length;
    return enough && length <= maxLength ? end : null;
  }

  static final _digit = RegExp(r'\d');
  static final _digitLike = RegExp(r'[\p{L}|]', unicode: true);
  static final _digitGroup = RegExp(r'\d+(?![\d.,:/])');
  static final _tenDigits = RegExp(r'^\d{10}$');

  // Folded. "TCKN", "T.C.K.N.", "TOKN" (OCR), "TC No", "T.C. Kimlik No", "Kimlik Numarası",
  // then an optional "/VKN" or "No", up to the number.
  static final _tcknLabel = RegExp(
    r'(?<![a-z\[])(?:t\.?\s?[cgo0]\.?\s?k\.?\s?[nhm](?:o|umarasi)?|t\.?\s?c\.?\s?(?:k\.?\s?)?no|'
    r'(?:t\.?\s?[cgo0]\.?\s?)?kimlik(?:\s?(?:no|nu|numarasi))?)(?![a-z])'
    r'(?:[^\da-z\[]{0,4}(?:vkn|no|numarasi)(?![a-z]))?[^\da-z\[]{0,6}',
  );
  static final _taxWordBefore = RegExp(r'vergi\W*$');
  static final _vknBefore = RegExp(r'vkn\W*$');
  static final _customerBefore = RegExp(r'(?:ter\S|alici)\W*(?:vkn\W*)?$');

  // ---- patterns ----------------------------------------------------------------------------

  // Folded (see foldForMatching), so they match with or without Turkish letters. "baki?e" also
  // catches the OCR slip "Bakipe".
  static final _balanceLine = RegExp(
    r'\bbaki[a-z]?e(?:si|niz)?\b|\bkullanilabilir\b|\blimit(?:i|iniz|leri|ler)?\b|'
    r'\btoplam borc\b|\bhesap (?:no|numarasi)\b',
  );

  /// Bank screens only: statement / card totals and the account header line. ("Gencl" and
  /// "Fk Kart" are OCR slips of "Genel" and "Ek Kart".)
  static final _bankBalanceLine = RegExp(
    r'\bekstre toplam\w*|\bkart toplam\w*|\bgen\w{1,2}l toplam\w*|\bson odeme\b|'
    r'\basgari\b|\btoplam altin puan\b|\bdonem borc\w*|\bekstre borc\w*|'
    r'^\s*\d{3}\s?-\s?\d+\b.*\d,\d{2}\s?tl',
  );

  // "Hes.No:123", "Tes.No:123" (subscriber number), "Abone No 123": the number only.
  static final _bankAccountNumber = RegExp(
    r'\b(?:hes|tes|abone|tesisat)\.?\s?(?:no|numarasi)\s*[:.]?\s*\d[\d\-]*',
    caseSensitive: false,
  );

  // Text before "-FAST-", "EFT", "HAVALE": the name of the person or company on the other side.
  static final _transferParty = RegExp(
    r'^(.*?)[\s\-]*(fast|eft|havale)\b',
    caseSensitive: false,
  );

  // "9792 ******", "5170*******3717": the first digits of the card are still visible.
  static final _cardFirstDigits = RegExp(
    r'(?<![\d*•])\d{4}[ \-]?[*xX•]+[\d*xX•]*',
  );
  static final _nameLabel = RegExp(
    r'\b(?:sayin|ad soyad|adi soyadi|kart sahibi|hesap sahibi|musteri)\b',
  );

  /// What may follow a label without being a name ("MÜŞTERİ NÜSHASI", "Sayın Müşterimiz"...).
  static final _notAName = RegExp(
    r'^(?:nusha|kopya|temsilci|hizmet|memnuniyet|no\b|numara|bilgi|kodu|sozlesme|adi\b)',
  );

  static final _email = RegExp(
    r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}',
  );

  // TR + 2 check digits + 22 digits, with spaces; OCR may drop or add a digit, and apps print
  // partly hidden ones ("TR12 3456 **** **** **** 1234").
  static final _iban = RegExp(
    r'(?<![A-Za-z0-9])TR[ \u00a0]?[\dO] ?[\dO](?:[ \u00a0]?[\dO*xX•]){16,22}(?![\dO*])',
    caseSensitive: false, // OCR sometimes returns "tr33" or "Tr33"
  );

  // "4543 **** **** 1234", "4543 12** **** 1234", "**** **** **** 1234": must hide something.
  static final _cardPartial = RegExp(
    r'(?<![\w*•])(?:[\d*xX•]{4}[ -]?){2,3}[\d*xX•]{4}(?![\w*•])',
  );

  // 13-19 digits, optionally separated by single spaces or dashes.
  static final _cardNumber = RegExp(
    r'(?<![A-Za-z0-9])[\dOo](?:[ -]?[\dOo]){12,18}(?![A-Za-z0-9])',
  );

  static final _tckn = RegExp(r'(?<!\d)[1-9]\d{10}(?!\d)');

  // Separators inside a phone number: space, dot, dash (never a line break).
  static const _sep = r'[ \u00a0.\-]?';

  // With a country code. Handled BEFORE the card rule: "0090 532 123 45 67" has 14 digits.
  static final _phoneInternational = RegExp(
    r'(?<!\d)(?:\+90|0090)' +
        _sep +
        r'\(?0?[2-5]\d{2}\)?' +
        _sep +
        r'\d{3}' +
        _sep +
        r'\d{2}' +
        _sep +
        r'\d{2}(?!\d)',
  );

  // 0212 555 12 34 / 0 (532) 123 45 67 / 532 123 45 67.
  static final _phoneLocal = RegExp(
    r'(?<!\d)(?:\(?0' +
        _sep +
        r'\(?[2-5]\d{2}\)?|\(?5\d{2}\)?)' +
        _sep +
        r'\d{3}' +
        _sep +
        r'\d{2}' +
        _sep +
        r'\d{2}(?!\d)',
  );

  static final _noisyIban = RegExp(
    r'(?<![A-Za-z0-9])TR {0,2}[\dO]{2}(?: {0,2}[\dO*xX•]){16,22}(?![\dO*])',
    caseSensitive: false,
  );
  static final _noisyCard = RegExp(
    r'(?<![A-Za-z0-9])[\dOo](?:[ -]{0,2}[\dOo]){12,18}(?![A-Za-z0-9])',
  );

  // Candidates for a TCKN or a phone number with one OCR error; the accept rules decide.
  static final _noisyTckn = RegExp(
    r'(?<![A-Za-z0-9])[\dOo](?: ?[\dOo]){10}(?![A-Za-z0-9])',
  );
  static final _noisyPhone = RegExp(
    r'(?<![A-Za-z0-9+])[+(]?[\dOo](?:[ \u00a0.\-()]{0,2}[\dOo]){9,13}(?![A-Za-z0-9])',
  );

  // ---- bank slips: the card holder's name ----------------------------------------------------

  static final _hiddenCard = RegExp(r'\*{3,}|•{3,}');
  static final _nameLike = RegExp(
    r"^[A-ZÇĞİIÖŞÜa-zçğıöşü][A-ZÇĞİIÖŞÜa-zçğıöşü.'’]+(?: [A-ZÇĞİIÖŞÜa-zçğıöşü][A-ZÇĞİIÖŞÜa-zçğıöşü.'’]+){1,3}$",
  );

  /// Lines of a POS slip that are the card holder's name: letters only, two to four words, right
  /// after the (hidden) card number or "Satış", or right before "Toplam Tutar" / the sale amount.
  static Set<int> _slipNameLines(List<String> lines) {
    final result = <int>{};
    String? previous;
    for (var i = 0; i < lines.length; i++) {
      final text = lines[i].trim();
      if (text.isEmpty) continue;
      final folded = foldForMatching(text);
      if (_nameLike.hasMatch(text) && previous != null) {
        var next = '';
        for (var j = i + 1; j < lines.length; j++) {
          if (lines[j].trim().isNotEmpty) {
            next = foldForMatching(lines[j].trim());
            break;
          }
        }
        final afterCard =
            _hiddenCard.hasMatch(previous) || previous.startsWith('satis');
        final beforeAmount = RegExp(
          r'^(?:toplam tutar|taksitli satis tutari|tutar)',
        ).hasMatch(next);
        if ((afterCard || beforeAmount) && !_notAName.hasMatch(folded)) {
          result.add(i);
        }
      }
      previous = _hiddenCard.hasMatch(text) ? text : folded;
    }
    return result;
  }

  // ---- validators --------------------------------------------------------------------------

  static bool _hasHiddenDigits(String match, String before) =>
      RegExp(r'[*xX•]').hasMatch(match);

  static bool _hasOneDoubleGap(String match) =>
      RegExp(r'[ \-]{2}').allMatches(match).length == 1;

  static String _zeroForO(String text) =>
      text.replaceAll('O', '0').replaceAll('o', '0');

  /// A candidate made mostly of the letters O or x is a word, not a number.
  static bool _hasEnoughDigits(String match, String before) =>
      RegExp(r'[\d*•]').allMatches(match).length >= 8;

  /// "8690123456789", also with more text after it: a valid EAN-13 with Turkey's prefix.
  static bool _startsWithBarcode(String match) {
    final code = RegExp(r'^869\d{10}(?!\d)').stringMatch(match);
    if (code == null) return false;
    var sum = 0;
    for (var i = 0; i < 13; i++) {
      sum += (code.codeUnitAt(i) - 0x30) * (i.isOdd ? 3 : 1);
    }
    return sum % 10 == 0;
  }

  /// A phone number once every O is a 0 and at most one space is taken out.
  static bool _isPhoneWithOneError(String match) {
    final text = _zeroForO(match);
    bool isPhone(String candidate) => [
      _phoneInternational,
      _phoneLocal,
    ].any((pattern) => pattern.stringMatch(candidate) == candidate);
    if (isPhone(text)) return true;
    for (var i = 0; i < text.length; i++) {
      if (text[i] == ' ' && isPhone(text.replaceRange(i, i + 1, ''))) {
        return true;
      }
    }
    return false;
  }

  static bool _isLuhnCard(String match, String before) {
    final digits = match.replaceAll(RegExp(r'\D'), '');
    return digits.length >= 13 && digits.length <= 19 && _luhn(digits);
  }

  static bool _luhn(String digits) {
    var sum = 0;
    var doubleIt = false;
    for (var i = digits.length - 1; i >= 0; i--) {
      var value = digits.codeUnitAt(i) - 0x30;
      if (doubleIt) {
        value *= 2;
        if (value > 9) value -= 9;
      }
      sum += value;
      doubleIt = !doubleIt;
    }
    return sum % 10 == 0;
  }

  /// The official TCKN rule: 11 digits, first not 0,
  /// d10 = ((d1+d3+d5+d7+d9)*7 - (d2+d4+d6+d8)) mod 10, d11 = (d1+...+d10) mod 10.
  static bool _isValidTckn(String match, String before) {
    if (match.length != 11 || match[0] == '0') return false;
    final d = match.codeUnits.map((unit) => unit - 0x30).toList();
    final odd = d[0] + d[2] + d[4] + d[6] + d[8];
    final even = d[1] + d[3] + d[5] + d[7];
    final tenth = ((odd * 7 - even) % 10 + 10) % 10;
    if (d[9] != tenth) return false;
    final eleventh = d.take(10).fold(0, (sum, digit) => sum + digit) % 10;
    return d[10] == eleventh;
  }

  /// A 10-digit number right after "VKN", "Vergi No", "V.D." is a seller's tax number (public,
  /// and needed to recognise the merchant later), not a phone number.
  static bool _notATaxNumber(String match, String before) {
    final start = before.length > 24
        ? before.substring(before.length - 24)
        : before;
    return !RegExp(r'vkn|vergi|v\.\s?d|\bvd\b|mersis|sicil')
        .hasMatch(foldForMatching(start));
  }
}
