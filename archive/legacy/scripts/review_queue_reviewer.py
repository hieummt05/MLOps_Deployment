#!/usr/bin/env python3
"""
Data reviewer script for Vietnamese NLP review queue.
Applies annotation guideline rules to assign manual labels.
"""
import csv
import re
from collections import Counter

INPUT_PATH = "annotations/google_play_reviews_corpus_review_queue.csv"
OUTPUT_PATH = "annotations/google_play_reviews_corpus_review_queue_claude_reviewed.csv"

# ============================================================
# SPAM / DROP patterns
# ============================================================
SPAM_PATTERNS = [
    r'vaytotnat|vaytot\.?nat|vay\s*tot\s*nhat|VayTotNhat',
    r'gõ\s+.*nhận\s+\d+tr',
    r'kẹt\s+(vô|vào)\s+\w+\s+đi\s+nhận',
    r'cần\s+vay\s+gõ',
    r'tải\s+ngay\s+.*nhận\s+tiền',
    r'cần\s+\d+tr\s+gõ',
]
SPAM_RE = re.compile('|'.join(SPAM_PATTERNS), re.IGNORECASE)

# Negation prefixes
NEGATION_WORDS = ['không', 'ko', 'k ', 'chẳng', 'chả', 'đéo', 'đ ', 'hông',
                  'chưa', 'chẳng', 'mất', 'hết', 'never']

def normalize_text(text):
    """Normalize Vietnamese text for matching."""
    t = text.lower().strip()
    # Common abbreviations
    t = re.sub(r'\bk\b', 'không', t)
    t = re.sub(r'\bko\b', 'không', t)
    t = re.sub(r'\bkh\b', 'không', t)
    t = re.sub(r'\bdc\b', 'được', t)
    t = re.sub(r'\bđc\b', 'được', t)
    t = re.sub(r'\bdk\b', 'được', t)
    t = re.sub(r'\bđk\b', 'được', t)
    t = re.sub(r'\bvs\b', 'với', t)
    t = re.sub(r'\bngta\b', 'người ta', t)
    t = re.sub(r'\bnma\b', 'nhưng mà', t)
    t = re.sub(r'\bdell?\b', 'không', t)
    return t

def has_negation_before(text_lower, keyword, window=20):
    """Check if there's a negation word within `window` chars before the keyword."""
    idx = text_lower.find(keyword.lower())
    if idx < 0:
        return False
    prefix = text_lower[max(0, idx-window):idx]
    return any(neg in prefix for neg in NEGATION_WORDS)

def classify_sentiment(text, score):
    """Classify sentiment with score as strong signal + text analysis."""
    score = int(score) if score else 3
    text_lower = normalize_text(text)
    text_len = len(text.split())
    
    # Strong text signals
    strong_neg_phrases = [
        'rất tệ', 'quá tệ', 'tệ lắm', 'tệ quá', 'tệ vô cùng',
        'rác', 'rác rưởi', 'rác rưỡi', 'lừa đảo', 'lừa', 'scam',
        'thất vọng', 'quá thất vọng', 'bực mình', 'bực bội',
        'kinh khủng', 'tồi tệ', 'vô dụng', 'hối hận',
        'gỡ app', 'gỡ luôn', 'xóa app', 'uninstall',
        '1 sao', 'một sao', 'mất tiền oan', 'ăn cắp', 'ăn cướp',
        'không ra gì', 'tệ nhất', 'dở nhất', 'tồi nhất', 'chán nhất',
        'như cc', 'như cứt', 'như quần', 'hãm', 'ngu', 'đần',
        'cực kỳ tệ', 'siêu tệ', 'quá chán', 'quá dở',
    ]
    strong_pos_phrases = [
        'tuyệt vời', 'rất tốt', 'rất hay', 'xuất sắc', 'hoàn hảo',
        'rất thích', 'rất hài lòng', 'quá tốt', 'quá hay',
        'dễ dùng', 'dễ sử dụng', 'tiện lợi', 'rất tiện',
        'tốt lắm', 'hay lắm', 'thích lắm', '5 sao', 'năm sao',
        'đỉnh cao', 'đáng dùng', 'nên dùng', 'rất mượt',
        'xài tốt', 'dùng tốt', 'chạy mượt', 'rất ổn', 'rất ok',
        'hài lòng', 'yêu app',
    ]
    
    has_strong_neg = any(p in text_lower for p in strong_neg_phrases)
    has_strong_pos = any(p in text_lower for p in strong_pos_phrases)
    
    # "nhưng"/"tuy" pattern: "app tốt nhưng [negative]" -> look at conclusion
    has_but = any(w in text_lower for w in ['nhưng', 'nhưng mà', 'tuy', 'tuy nhiên', 'mà '])
    
    # Negated positive = negative: "không tốt", "không được"
    neg_positive = any(
        has_negation_before(text_lower, w) 
        for w in ['tốt', 'được', 'ổn', 'hay', 'ok', 'tiện', 'hài lòng']
        if w in text_lower
    )
    
    # Bug/complaint indicators are inherently negative
    bug_indicators = ['bị lỗi', 'bị treo', 'bị văng', 'bị đứng', 'bị crash',
                      'bị đá ra', 'bị out', 'bị lag', 'bị giật', 'bị trừ',
                      'bị mất', 'lỗi', 'crash', 'văng', 'treo', 'đứng app',
                      'không vào được', 'không đăng nhập', 'không thanh toán',
                      'không chuyển', 'không mở được', 'không hoạt động',
                      'không dùng được', 'không xài được']
    has_bug = any(b in text_lower for b in bug_indicators)
    
    complaint_indicators = ['chờ lâu', 'chờ quá lâu', 'đợi lâu', 'giao trễ',
                           'giao chậm', 'phục vụ kém', 'phục vụ tệ', 'hỗ trợ tệ',
                           'hỗ trợ chậm', 'dịch vụ tệ', 'dịch vụ kém',
                           'không hỗ trợ', 'không phản hồi', 'không liên hệ']
    has_complaint = any(c in text_lower for c in complaint_indicators)
    
    # Scoring
    neg_signals = 0
    pos_signals = 0
    
    if has_strong_neg: neg_signals += 5
    if has_strong_pos: pos_signals += 5
    if neg_positive: neg_signals += 3
    if has_bug: neg_signals += 2
    if has_complaint: neg_signals += 2
    
    # Score-based signal (strong for 1 and 5)
    if score == 1: neg_signals += 3
    elif score == 2: neg_signals += 1.5
    elif score == 5: pos_signals += 3
    elif score == 4: pos_signals += 1.5
    
    # "nhưng" handling: if text starts positive but ends negative
    if has_but:
        # Find position of "nhưng", check what comes after
        but_pos = -1
        for bw in ['nhưng', 'tuy nhiên']:
            idx = text_lower.find(bw)
            if idx >= 0:
                but_pos = idx
                break
        if but_pos >= 0:
            after_but = text_lower[but_pos:]
            if any(n in after_but for n in strong_neg_phrases + bug_indicators + complaint_indicators):
                neg_signals += 2
            elif any(p in after_but for p in strong_pos_phrases):
                pos_signals += 2
    
    # Decision
    if neg_signals > pos_signals:
        return 'negative'
    elif pos_signals > neg_signals:
        return 'positive'
    else:
        # Tiebreaker: score
        if score <= 2: return 'negative'
        elif score >= 4: return 'positive'
        else: return 'neutral'

def classify_user_need(text, sentiment, score):
    """Classify user need based on text content."""
    text_lower = normalize_text(text)
    word_count = len(text.split())
    
    # Short text -> other (unless very clear)
    if word_count <= 3:
        # Still check for very clear signals
        if any(w in text_lower for w in ['bị lỗi', 'lỗi', 'crash', 'văng', 'treo', 'lag']):
            return 'bug_report'
        if any(w in text_lower for w in ['hỗ trợ tệ', 'cskh', 'giao hàng', 'tài xế']):
            return 'service_complaint'
        return 'other'
    
    # Bug patterns (strong)
    bug_strong = [
        'bị lỗi', 'lỗi', 'crash', 'văng ra', 'văng app', 'bị văng', 
        'treo', 'treo app', 'đứng app', 'đứng máy', 'đơ',
        'không vào được', 'không đăng nhập được', 'không đăng ký được',
        'không thanh toán được', 'không chuyển được', 'không chuyển tiền',
        'không mở được', 'không tải được', 'không cập nhật được',
        'không hoạt động', 'không dùng được', 'không xài được',
        'không sử dụng được', 'không load', 'không hiện',
        'bị đứng', 'bị treo', 'bị crash', 'bị văng',
        'bị đá ra', 'đá ra', 'bị out', 'out ra', 'bị thoát',
        'tự tắt', 'tự thoát', 'tự đóng',
        'bị lag', 'lag', 'giật', 'bị giật',
        'không liên kết', 'không kết nối',
        'trừ tiền', 'bị trừ', 'mất tiền 2 lần', 'trừ tiền 2 lần',
        'tự trừ tiền', 'tự động trừ',
        'giao dịch thất bại', 'giao dịch lỗi', 'chuyển tiền lỗi',
        'lỗi giao diện', 'lỗi hệ thống', 'lỗi app', 'lỗi ứng dụng',
        'lỗi thanh toán', 'lỗi chuyển tiền', 'lỗi đăng nhập',
        'lỗi kết nối', 'lỗi máy chủ', 'lỗi server',
        'bug', 'error',
        'không nạp được', 'không rút được',
        'không quét được', 'không scan được', 'không nhận diện',
        'không xác nhận', 'không phản hồi',
        'lỗi liên tục', 'lỗi hoài', 'lỗi suốt',
        'gián đoạn', 'bị gián đoạn',
        'mất tiền', 'tiền không về', 'tiền không nhận',
        'quét gương mặt lỗi', 'xác minh lỗi',
        'bị đóng băng', 'đóng băng giao diện',
        'không vuốt được', 'không chọn được',
    ]
    
    # Feature request patterns
    feature_patterns = [
        'nên thêm', 'nên có', 'mong có thêm', 'mong thêm',
        'cần thêm', 'thêm tính năng', 'thêm chức năng',
        'giá mà', 'ước gì', 'nếu có thêm', 'đề xuất',
        'cải thiện', 'cập nhật thêm', 'bổ sung',
        'chế độ tối', 'dark mode',
        'nên cải thiện', 'nên update', 'nên cập nhật',
        'cần cải thiện', 'cần nâng cấp',
        'mong app', 'mong nhà phát triển',
        'bỏ quảng cáo', 'bớt quảng cáo',
        'quá nhiều quảng cáo', 'nhiều quảng cáo',
        'tối ưu', 'cải tiến',
        'nên bỏ', 'nên sửa',
        'xem lại', 'nên xem lại',
    ]
    
    # Support patterns
    support_patterns = [
        'cho hỏi', 'cho mình hỏi', 'làm sao để',
        'làm thế nào', 'cách nào', 'hướng dẫn',
        'ai giúp', 'giúp mình', 'giúp tôi', 'giúp em',
        'xin hỏi', 'xin hướng dẫn', 'chỉ giúp',
        'cách đổi', 'cách xóa', 'cách hủy',
        'tại sao', 'vì sao',
    ]
    
    # Service complaint patterns
    service_patterns = [
        'cskh', 'chăm sóc khách hàng', 'nhân viên hỗ trợ',
        'giao hàng', 'ship', 'shipper', 'vận chuyển',
        'hoàn tiền', 'hoàn trả', 'refund', 'trả tiền',
        'tài xế', 'lái xe',
        'giao trễ', 'giao chậm', 'giao muộn', 'giao sai',
        'thái độ', 'phục vụ kém', 'phục vụ tệ',
        'khiếu nại', 'phản ánh',
        'chờ lâu', 'chờ quá lâu', 'đợi lâu', 'đợi quá lâu',
        'chính sách', 'quy trình',
        'không hỗ trợ', 'hỗ trợ chậm', 'hỗ trợ tệ',
        'dịch vụ kém', 'dịch vụ tệ', 'dịch vụ rất tệ',
        'hủy đơn', 'hủy chuyến', 'không hủy được',
        'giữ tiền', 'giữ lại',
        'không trả', 'không hoàn',
        'nhân viên', 'bộ phận',
        'không liên hệ', 'liên hệ không được',
        'chửi', 'xúc phạm', 'thiếu chuyên nghiệp',
        'gọi điện', 'liên hệ',
        'số tiền lớn', 'giữ lại', 'bức xúc',
        'không giao', 'giao thiếu', 'giao nhầm',
        'đợi', 'chờ',
    ]
    
    # Count matches
    bug_count = sum(1 for p in bug_strong if p in text_lower)
    feature_count = sum(1 for p in feature_patterns if p in text_lower)
    support_count = sum(1 for p in support_patterns if p in text_lower)
    service_count = sum(1 for p in service_patterns if p in text_lower)
    
    # Weighted scores
    scores = {
        'bug_report': bug_count * 2.0,
        'feature_request': feature_count * 2.0,
        'support_need': support_count * 1.8,
        'service_complaint': service_count * 1.2,
    }

    # If sentiment is positive, service/complaint keywords likely describe
    # good service, not a complaint. Suppress service_complaint.
    if sentiment == 'positive':
        # Only keep service_complaint if there are explicit negative service phrases
        neg_service = ['phục vụ kém', 'phục vụ tệ', 'hỗ trợ tệ', 'hỗ trợ chậm',
                       'dịch vụ kém', 'dịch vụ tệ', 'không hỗ trợ', 'chờ lâu',
                       'giao trễ', 'giao chậm', 'không hủy được', 'khiếu nại',
                       'chửi', 'xúc phạm']
        has_neg_service = any(ns in text_lower for ns in neg_service)
        if not has_neg_service:
            scores['service_complaint'] = 0

    # Context boosts
    # If score=1 and text mentions specific app behavior -> bug or complaint
    if int(score) <= 2:
        if bug_count > 0:
            scores['bug_report'] += 1
        if service_count > 0:
            scores['service_complaint'] += 1
    
    # Get best
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return 'other'
    
    # Resolve ties per guideline: bug > service > feature > support
    if bug_count > 0 and service_count > 0:
        # Bug takes priority when system error is clear
        if bug_count >= service_count:
            return 'bug_report'
        # If more service mentions, it's about the service process
        return 'service_complaint'
    
    return best

def is_spam(text):
    return bool(SPAM_RE.search(text))

def is_drop(text):
    """Check if text should be dropped."""
    cleaned = re.sub(r'[^\w\s]', '', text).strip()
    if len(cleaned) <= 1:
        return True, 'quá ngắn hoặc vô nghĩa'
    if len(set(cleaned.replace(' ', ''))) <= 1:
        return True, 'ký tự lặp vô nghĩa'
    if is_spam(text):
        return True, 'spam quảng cáo vay tiền'
    return False, ''

def review_row(row):
    text = row['cleaned_text'] or row['raw_text'] or ''
    score = row.get('score', '3')
    existing_sentiment = row.get('sentiment', '')
    existing_need = row.get('user_need', '')
    
    # Check drop
    should_drop, drop_reason = is_drop(text)
    if should_drop:
        return '', '', 'drop', drop_reason
    
    # Classify
    manual_sentiment = classify_sentiment(text, score)
    manual_user_need = classify_user_need(text, manual_sentiment, score)
    review_decision = 'keep'
    reviewer_note = ''
    
    # Generate notes for significant changes
    notes = []
    if manual_sentiment != existing_sentiment and existing_sentiment:
        notes.append(f'sentiment: {existing_sentiment}->{manual_sentiment}')
    if manual_user_need != existing_need and existing_need and existing_need != 'other':
        notes.append(f'user_need: {existing_need}->{manual_user_need}')
    
    primary_flag = row.get('primary_flag', '')
    if primary_flag == 'possible_spam' and review_decision == 'keep':
        notes.append('flagged spam nhưng có nội dung')
    
    reviewer_note = '; '.join(notes)
    return manual_sentiment, manual_user_need, review_decision, reviewer_note

def main():
    with open(INPUT_PATH, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)
    
    total = len(rows)
    print(f"Read {total} rows")
    
    stats = {'keep': 0, 'drop': 0, 'unsure': 0}
    sentiment_changes = 0
    need_changes = 0
    
    for row in rows:
        ms, mn, rd, rn = review_row(row)
        row['manual_sentiment'] = ms
        row['manual_user_need'] = mn
        row['review_decision'] = rd
        row['reviewer_note'] = rn
        stats[rd] += 1
        if 'sentiment:' in rn: sentiment_changes += 1
        if 'user_need:' in rn: need_changes += 1
    
    # Validation
    assert len(rows) == total
    for row in rows:
        assert row['review_decision'] in ('keep', 'drop', 'unsure')
        if row['review_decision'] == 'keep':
            assert row['manual_sentiment'] in ('positive', 'negative', 'neutral')
            assert row['manual_user_need'] in ('feature_request', 'bug_report', 'support_need', 'service_complaint', 'other')
    
    with open(OUTPUT_PATH, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    
    # Report
    keep_rows = [r for r in rows if r['review_decision'] == 'keep']
    sent_dist = Counter(r['manual_sentiment'] for r in keep_rows)
    need_dist = Counter(r['manual_user_need'] for r in keep_rows)
    
    print(f"\nWrote {total} rows to {OUTPUT_PATH}")
    print(f"\n=== DECISION ===")
    for k in ['keep', 'drop', 'unsure']:
        print(f"  {k}: {stats[k]}")
    print(f"\n=== SENTIMENT (keep) ===")
    for k, v in sent_dist.most_common():
        print(f"  {k}: {v}")
    print(f"\n=== USER NEED (keep) ===")
    for k, v in need_dist.most_common():
        print(f"  {k}: {v}")
    print(f"\nSentiment changes from original: {sentiment_changes}")
    print(f"User need changes from original: {need_changes}")
    
    # Show sentiment change samples
    changes = [r for r in rows if 'sentiment:' in r.get('reviewer_note', '') and r['review_decision'] == 'keep']
    if changes:
        print(f"\n=== SENTIMENT CHANGE SAMPLES (top 10) ===")
        for r in changes[:10]:
            print(f"  id={r['id']}, score={r['score']}: {r['reviewer_note']}")
            print(f"    text: {r['cleaned_text'][:100]}")
    
    # Show drop samples
    drops = [r for r in rows if r['review_decision'] == 'drop']
    if drops:
        print(f"\n=== DROP SAMPLES (top 10) ===")
        for r in drops[:10]:
            print(f"  id={r['id']}: [{r['reviewer_note']}] {r['cleaned_text'][:80]}")

if __name__ == '__main__':
    main()
