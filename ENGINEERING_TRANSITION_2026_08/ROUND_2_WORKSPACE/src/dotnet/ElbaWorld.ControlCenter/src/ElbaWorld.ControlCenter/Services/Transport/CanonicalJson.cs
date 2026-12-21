using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace ElbaWorld.ControlCenter.Services.Transport;

public static class CanonicalJson
{
    public static byte[] Serialize(JsonElement value)
    {
        var builder = new StringBuilder();
        Write(value, builder);
        return Encoding.UTF8.GetBytes(builder.ToString());
    }

    public static string Sha256(JsonElement value) => Convert.ToHexStringLower(SHA256.HashData(Serialize(value)));

    private static void Write(JsonElement value, StringBuilder output)
    {
        switch (value.ValueKind)
        {
            case JsonValueKind.Object:
                output.Append('{');
                bool firstProperty = true;
                foreach (JsonProperty property in value.EnumerateObject().OrderBy(item => item.Name, StringComparer.Ordinal))
                {
                    if (!firstProperty) output.Append(',');
                    firstProperty = false;
                    WriteString(property.Name, output);
                    output.Append(':');
                    Write(property.Value, output);
                }
                output.Append('}');
                break;
            case JsonValueKind.Array:
                output.Append('[');
                bool firstItem = true;
                foreach (JsonElement item in value.EnumerateArray())
                {
                    if (!firstItem) output.Append(',');
                    firstItem = false;
                    Write(item, output);
                }
                output.Append(']');
                break;
            case JsonValueKind.String:
                WriteString(value.GetString() ?? string.Empty, output);
                break;
            case JsonValueKind.Number:
                output.Append(RenderNumber(value));
                break;
            case JsonValueKind.True: output.Append("true"); break;
            case JsonValueKind.False: output.Append("false"); break;
            case JsonValueKind.Null: output.Append("null"); break;
            default: throw new JsonException("Unsupported canonical JSON value.");
        }
    }

    private static void WriteString(string value, StringBuilder output)
    {
        output.Append('"');
        for (int index = 0; index < value.Length; index++)
        {
            char character = value[index];
            switch (character)
            {
                case '"': output.Append("\\\""); continue;
                case '\\': output.Append("\\\\"); continue;
                case '\b': output.Append("\\b"); continue;
                case '\f': output.Append("\\f"); continue;
                case '\n': output.Append("\\n"); continue;
                case '\r': output.Append("\\r"); continue;
                case '\t': output.Append("\\t"); continue;
            }
            if (character < 0x20)
            {
                output.Append("\\u").Append(((int)character).ToString("x4", CultureInfo.InvariantCulture));
                continue;
            }
            if (char.IsHighSurrogate(character))
            {
                if (index + 1 >= value.Length || !char.IsLowSurrogate(value[index + 1]))
                    throw new JsonException("Lone UTF-16 surrogate is not valid Unicode/JCS.");
                output.Append(character).Append(value[++index]);
                continue;
            }
            if (char.IsLowSurrogate(character)) throw new JsonException("Lone UTF-16 surrogate is not valid Unicode/JCS.");
            output.Append(character);
        }
        output.Append('"');
    }

    private static string RenderNumber(JsonElement element)
    {
        string raw = element.GetRawText();
        if (!raw.Contains('.') && !raw.Contains('e', StringComparison.OrdinalIgnoreCase))
            return BigInteger.Parse(raw, CultureInfo.InvariantCulture).ToString(CultureInfo.InvariantCulture);

        double value = element.GetDouble();
        if (!double.IsFinite(value)) throw new JsonException("Non-finite JSON number is not canonicalizable.");
        if (value == 0d) return "0";
        string shortest = value.ToString("R", CultureInfo.InvariantCulture).ToLowerInvariant();
        int exponentMarker = shortest.IndexOf('e');
        int exponent;
        string mantissa;
        if (exponentMarker >= 0)
        {
            mantissa = shortest[..exponentMarker];
            exponent = int.Parse(shortest[(exponentMarker + 1)..], NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture);
        }
        else
        {
            mantissa = shortest;
            string unsigned = shortest.TrimStart('-');
            int unsignedPoint = unsigned.IndexOf('.');
            exponent = unsignedPoint >= 0
                ? (unsigned[..unsignedPoint].TrimStart('0').Length > 0
                    ? unsignedPoint - 1
                    : -unsigned[(unsignedPoint + 1)..].TakeWhile(character => character == '0').Count() - 1)
                : unsigned.Length - 1;
        }

        if (exponent is >= -6 and < 21)
            return decimal.Parse(shortest, NumberStyles.Float, CultureInfo.InvariantCulture)
                .ToString("0.############################", CultureInfo.InvariantCulture);

        if (exponentMarker < 0)
        {
            string scientific = value.ToString("E17", CultureInfo.InvariantCulture).ToLowerInvariant();
            int marker = scientific.IndexOf('e');
            mantissa = scientific[..marker].TrimEnd('0').TrimEnd('.');
            exponent = int.Parse(scientific[(marker + 1)..], CultureInfo.InvariantCulture);
        }
        mantissa = mantissa.TrimEnd('0').TrimEnd('.');
        return $"{mantissa}e{(exponent >= 0 ? "+" : "-")}{Math.Abs(exponent)}";
    }
}
