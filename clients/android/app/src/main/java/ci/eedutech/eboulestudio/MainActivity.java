package ci.eedutech.eboulestudio;

import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.content.Context;
import android.graphics.Color;
import android.net.Uri;
import android.text.InputType;
import android.view.View;
import android.view.ViewGroup;
import android.widget.*;
import java.net.URI;

/** Client pilote : ouvre le studio HTTPS dans le navigateur de confiance.
 * Aucun jeton, WebView, permission de stockage ou modèle embarqué.
 */
public class MainActivity extends Activity {
    private EditText address;
    private TextView message;
    private int dp(int n){return (int)(n*getResources().getDisplayMetrics().density+.5f);}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        LinearLayout panel=new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(24),dp(24),dp(24),dp(24));
        panel.setBackgroundColor(Color.rgb(244,247,246));
        panel.setOnApplyWindowInsetsListener((view,insets)->{
            view.setPadding(dp(24)+insets.getSystemWindowInsetLeft(),dp(24)+insets.getSystemWindowInsetTop(),
                dp(24)+insets.getSystemWindowInsetRight(),dp(24)+insets.getSystemWindowInsetBottom());
            return insets;
        });
        TextView title=new TextView(this);title.setText("ÉBOULÉ STUDIO");title.setTextSize(28);title.setTextColor(Color.rgb(18,59,59));
        panel.addView(title);
        TextView intro=new TextView(this);intro.setText("Client de pilotage privé\nConnectez-vous au studio principal depuis votre navigateur. Les calculs restent sur votre ordinateur ou serveur.");intro.setTextSize(16);
        panel.addView(intro);
        address=new EditText(this);address.setSingleLine(true);address.setHint("https://studio.exemple:7864");
        address.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        address.setText(getPreferences(Context.MODE_PRIVATE).getString("studio",""));
        panel.addView(address,new LinearLayout.LayoutParams(-1,-2));
        Button open=new Button(this);open.setText("Ouvrir le studio");panel.addView(open);
        Button forget=new Button(this);forget.setText("Effacer l’adresse");panel.addView(forget);
        message=new TextView(this);message.setText("HTTPS et certificat de confiance obligatoires. Aucun jeton enregistré dans cette application.");panel.addView(message);
        open.setOnClickListener(v->connect());
        forget.setOnClickListener(v->{getPreferences(Context.MODE_PRIVATE).edit().remove("studio").apply();address.setText("");message.setText("Adresse effacée.");});
        ScrollView scroll=new ScrollView(this);scroll.addView(panel);setContentView(scroll);
    }
    private void connect(){
        try{
            URI u=new URI(address.getText().toString().trim());
            if(!"https".equalsIgnoreCase(u.getScheme())||u.getHost()==null||u.getRawUserInfo()!=null||
               u.getRawQuery()!=null||u.getRawFragment()!=null||
               !(u.getRawPath().isEmpty()||"/".equals(u.getRawPath()))||u.getPort()>65535)
                throw new IllegalArgumentException();
            String base=new URI("https",null,u.getHost(),u.getPort(),"/",null,null).toASCIIString();
            getPreferences(Context.MODE_PRIVATE).edit().putString("studio",base).apply();
            Intent launch=new Intent(Intent.ACTION_VIEW,Uri.parse(base));
            launch.addCategory(Intent.CATEGORY_BROWSABLE);
            startActivity(launch);
            message.setText("Studio ouvert dans le navigateur. Vérifiez son certificat.");
        }catch(Exception ex){message.setText("Adresse HTTPS invalide ou navigateur indisponible.");}
    }
}
