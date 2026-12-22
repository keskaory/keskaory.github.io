// Two small changes to how three.js lights every material. Import this before any is compiled.
//   - close to a lamp the light levels off into a pool instead of burning out
//   - cloth and paper (material.defines.SOFT_CLOTH) let light wrap a little round their folds,
//     and don't glint; MATTE only drops the glint (plaster: there's none to see, and it's most of the picture)
import * as THREE from "three";

const chunk = THREE.ShaderChunk;
chunk.lights_physical_pars_fragment = chunk.lights_physical_pars_fragment
  .replace(/float dotNL = saturate\( dot\( geometryNormal, directLight\.direction \) \);(\s*vec3 irradiance = )/,
    `#ifdef SOFT_CLOTH
	float dotNL = saturate( ( dot( geometryNormal, directLight.direction ) + 0.35 ) / 1.35 );
	#else
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	#endif$1`)
  .replace(/(vec3 irradiance = dotNL \* directLight\.color;)/,
    "$1\n\tirradiance /= 1.0 + 0.16 * max( irradiance.r, max( irradiance.g, irradiance.b ) );")
  .replace(/reflectedLight\.directSpecular \+= irradiance \* BRDF_GGX\(([^;]*)\);/,
    "\n\t#if !defined( SOFT_CLOTH ) && !defined( MATTE )\n\treflectedLight.directSpecular += min( irradiance * BRDF_GGX($1), vec3( 4.0 ) );\n\t#endif\n")
  .replace(/(reflectedLight\.directSpecular \+= lightColor \* fresnel \* LTC_Evaluate\([^;]*;)/, "\n\t#if !defined( SOFT_CLOTH ) && !defined( MATTE )\n\t$1\n\t#endif\n");
if (!chunk.lights_physical_pars_fragment.includes("SOFT_CLOTH\n\tfloat")) console.warn("soft-light: three.js changed under the light patch");
