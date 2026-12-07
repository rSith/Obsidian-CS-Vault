//Step 0 – Import Scanner and create the class
import java.util.Scanner;

public class DecimalToIEEEDouble {

    //Step 1 – Create the conversion method
    static String toIEEE(double x) {

        // 1. Find sign bit
        String sign;

        if (x < 0) {
            sign = "1"; // Negative → 1
        } else {
            sign = "0"; // Positive → 0
        }

        x = Math.abs(x); //removes the negative sign.

        // 2. Handle zero (special value)
        
        /* For double precision, zero contains: 
            1 sign bit, 11 zero exponent bits, 52 mantissa bits
        */
        
        if (x == 0) {
            String exponent = "00000000000"; //Creates 11 zeros.
            String mantissa = "0".repeat(52); //repeats the character "0" 52 times.

            return sign + " " + exponent + " " + mantissa; //Joins the three sections.
        }

        // 3. Convert integer part to binary
        long integer = (long) x; //Separates the integer part from the decimal number.
        String intBinary = Long.toBinaryString(integer); //Converts the integer into binary.
 
        // 4. Convert fractional part to binary
        double fraction = x - integer; //Separate the fractional part
        String fracBinary = ""; //initialize a place to store the binary fraction digits

        while (fraction > 0 && fracBinary.length() < 1100) {
    // Loop continues while, the fraction is greater than zero and 1100 limit 
            fraction = fraction * 2; //Multiply the fraction by 2

            if (fraction >= 1) {
                //If the multiplication result is greater than or equal to 1, add binary digit 1, subtract 1 to keep only the remaninig fractional part.
                fracBinary = fracBinary + "1";
                fraction = fraction - 1;
            } else {
                //if the multiplication result is less than 1, add binary digit 0, and keep the fraction part as it is.
                fracBinary = fracBinary + "0";
            }
        }

        // 5. Normalise binary numberz
        String binary = intBinary + fracBinary; //Join the integer and fractional binary parts(decimal point is temporarily removed when joining the strings)

        int point = intBinary.length(); //Find the original binary point position
        int firstOne = binary.indexOf("1"); //indexOf("1") finds the position of the first occurrence of digit 1.

        int exponentValue = point - firstOne - 1; //Calculate the exponent

        String mantissa = binary.substring(firstOne + 1); //Extract the mantissa (substring() extracts part of a String, starting from the specified index.)

        // 6. Calculate biased exponent
        int biasedExponent = exponentValue + 1023; //double precision uses a bias of 1023. E = e + 1023

        String exponent = Integer.toBinaryString(biasedExponent); //Convert the biased exponent into binary

        while (exponent.length() < 11) {
            //Make sure the exponent has 11 bits
            exponent = "0" + exponent;
        }

        // 7. Make mantissa 52 bits
        mantissa = mantissa + "0".repeat(52); //Adds 52 zeros to the end.
        mantissa = mantissa.substring(0, 52); //Keeps only the first 52 characters.

        // 8. Combine all parts
        return sign + " " + exponent + " " + mantissa;
    }

    public static void main(String[] args) {

        Scanner sc = new Scanner(System.in);

        System.out.print("Enter decimal number: ");
        double number = sc.nextDouble();

        String result = toIEEE(number);

        System.out.println("\nIEEE 754 Double Precision:");
        System.out.println(result);

        sc.close();
    }
}
