import com.android.apksig.*;
import java.io.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.util.Collections;
import java.util.HexFormat;

public class Sign {
    public static void main(String[] args)throws Exception{
        File signed=new File(args[0]);
        if(args.length>1){
            char[] pass=System.getenv("POCKET_SIGNING").toCharArray();
            KeyStore ks=KeyStore.getInstance("PKCS12");
            try(InputStream in=new FileInputStream(args[2])){ks.load(in,pass);}
            PrivateKey key=(PrivateKey)ks.getKey("personal",pass);
            X509Certificate cert=(X509Certificate)ks.getCertificate("personal");
            ApkSigner.SignerConfig cfg=new ApkSigner.SignerConfig.Builder("P",key,Collections.singletonList(cert)).build();
            new ApkSigner.Builder(Collections.singletonList(cfg))
                .setInputApk(new File(args[1])).setOutputApk(signed).setMinSdkVersion(29)
                .setV1SigningEnabled(false).setV2SigningEnabled(true).setV3SigningEnabled(true)
                .setV4SigningEnabled(false).setAlignmentPreserved(false).build().sign();
        }
        // Simulate older verifiers too, otherwise API 29+ only needs the v3 signature.
        ApkVerifier.Result result=new ApkVerifier.Builder(signed).setMinCheckedPlatformVersion(24).build().verify();
        ApkVerifier.Result actual=new ApkVerifier.Builder(signed).build().verify();
        if(!actual.isVerified())throw new IllegalStateException("Android verification failed: "+actual.getErrors());
        if(!result.isVerified()||!result.isVerifiedUsingV2Scheme()||!result.isVerifiedUsingV3Scheme())
            throw new IllegalStateException("Verification failed v2="+result.isVerifiedUsingV2Scheme()+" v3="+result.isVerifiedUsingV3Scheme()+" "+result.getErrors());
        System.out.println("Verified v2 + v3. Certificate SHA-256 "+
            HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(result.getSignerCertificates().get(0).getEncoded())));
        if(!result.getWarnings().isEmpty())System.out.println(result.getWarnings());
    }
}
