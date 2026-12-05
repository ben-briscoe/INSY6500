package org.radiance.glue.cameo;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Small strict JSON codec for the versioned request/manifest seam, not SysML. */
public final class Json {
    private Json() { }

    public static Object parse(String text) {
        Parser parser = new Parser(text);
        Object value = parser.value();
        parser.space();
        if (parser.position != text.length()) { throw parser.error("Unexpected trailing input"); }
        return value;
    }

    public static Map<String, Object> object(Object value) {
        if (!(value instanceof Map<?, ?> map)) { throw new IllegalArgumentException("A JSON object is required"); }
        Map<String, Object> result = new LinkedHashMap<>();
        for (Map.Entry<?, ?> entry : map.entrySet()) {
            if (!(entry.getKey() instanceof String key)) { throw new IllegalArgumentException("A string key is required"); }
            result.put(key, entry.getValue());
        }
        return result;
    }

    public static List<Object> array(Object value) {
        if (!(value instanceof List<?> list)) { throw new IllegalArgumentException("A JSON array is required"); }
        return new ArrayList<>(list);
    }

    public static String string(Object value) {
        if (!(value instanceof String text)) { throw new IllegalArgumentException("A JSON string is required"); }
        return text;
    }

    public static String write(Object value) {
        if (value == null) { return "null"; }
        if (value instanceof String text) { return quote(text); }
        if (value instanceof Boolean) { return value.toString(); }
        if (value instanceof Number number) {
            if ((number instanceof Double && !Double.isFinite(number.doubleValue()))
                    || (number instanceof Float && !Float.isFinite(number.floatValue()))) {
                throw new IllegalArgumentException("JSON numbers must be finite");
            }
            return number.toString();
        }
        if (value instanceof Map<?, ?> map) {
            List<String> members = new ArrayList<>();
            for (Map.Entry<?, ?> entry : map.entrySet()) {
                members.add(quote(string(entry.getKey())) + ":" + write(entry.getValue()));
            }
            return "{" + String.join(",", members) + "}";
        }
        if (value instanceof Iterable<?> list) {
            List<String> members = new ArrayList<>();
            for (Object member : list) { members.add(write(member)); }
            return "[" + String.join(",", members) + "]";
        }
        throw new IllegalArgumentException("Unsupported JSON value type: " + value.getClass().getName());
    }

    private static String quote(String text) {
        StringBuilder result = new StringBuilder("\"");
        for (int index = 0; index < text.length(); index++) {
            char ch = text.charAt(index);
            switch (ch) {
                case '"' -> result.append("\\\"");
                case '\\' -> result.append("\\\\");
                case '\n' -> result.append("\\n");
                case '\r' -> result.append("\\r");
                case '\t' -> result.append("\\t");
                case '\b' -> result.append("\\b");
                case '\f' -> result.append("\\f");
                default -> {
                    if (ch < 0x20) { result.append(String.format("\\u%04x", (int) ch)); }
                    else { result.append(ch); }
                }
            }
        }
        return result.append('"').toString();
    }

    private static final class Parser {
        private final String text;
        private int position;
        private int depth;
        Parser(String text) { this.text = text; }
        IllegalArgumentException error(String message) {
            return new IllegalArgumentException(message + " at JSON offset " + position);
        }
        void space() { while (position < text.length() && " \t\r\n".indexOf(text.charAt(position)) >= 0) { position++; } }
        boolean take(char value) {
            space();
            if (position < text.length() && text.charAt(position) == value) { position++; return true; }
            return false;
        }
        Object value() {
            space();
            if (++depth > 256) { throw error("JSON nesting is too deep"); }
            try {
                if (position >= text.length()) { throw error("Missing JSON value"); }
                char ch = text.charAt(position);
                if (ch == '"') { return readString(); }
                if (take('{')) {
                    Map<String, Object> map = new LinkedHashMap<>();
                    if (take('}')) { return map; }
                    do {
                        space();
                        String key = readString();
                        if (!take(':')) { throw error("Expected ':'"); }
                        if (map.containsKey(key)) { throw error("Duplicate key: " + key); }
                        map.put(key, value());
                    } while (take(','));
                    if (!take('}')) { throw error("Expected '}'"); }
                    return map;
                }
                if (take('[')) {
                    List<Object> list = new ArrayList<>();
                    if (take(']')) { return list; }
                    do { list.add(value()); } while (take(','));
                    if (!take(']')) { throw error("Expected ']'"); }
                    return list;
                }
                for (String literal : List.of("true", "false", "null")) {
                    if (text.startsWith(literal, position)) {
                        position += literal.length();
                        return literal.equals("null") ? null : Boolean.valueOf(literal);
                    }
                }
                int start = position;
                while (position < text.length() && "-+0123456789.eE".indexOf(text.charAt(position)) >= 0) { position++; }
                String number = text.substring(start, position);
                if (!number.matches("-?(0|[1-9][0-9]*)(\\.[0-9]+)?([eE][+-]?[0-9]+)?")) {
                    throw error("Invalid JSON number");
                }
                return new BigDecimal(number);
            } finally { depth--; }
        }
        String readString() {
            if (position >= text.length() || text.charAt(position++) != '"') { throw error("Expected string"); }
            StringBuilder result = new StringBuilder();
            while (position < text.length()) {
                char ch = text.charAt(position++);
                if (ch == '"') { return result.toString(); }
                if (ch < 0x20) { throw error("Unescaped control character"); }
                if (ch != '\\') { result.append(ch); continue; }
                if (position >= text.length()) { throw error("Incomplete escape"); }
                char escaped = text.charAt(position++);
                switch (escaped) {
                    case '"', '\\', '/' -> result.append(escaped);
                    case 'b' -> result.append('\b');
                    case 'f' -> result.append('\f');
                    case 'n' -> result.append('\n');
                    case 'r' -> result.append('\r');
                    case 't' -> result.append('\t');
                    case 'u' -> {
                        if (position + 4 > text.length()) { throw error("Incomplete Unicode escape"); }
                        try { result.append((char) Integer.parseInt(text.substring(position, position + 4), 16)); }
                        catch (NumberFormatException error) { throw error("Invalid Unicode escape"); }
                        position += 4;
                    }
                    default -> throw error("Invalid escape");
                }
            }
            throw error("Unterminated string");
        }
    }
}
