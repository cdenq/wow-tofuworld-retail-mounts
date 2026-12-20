/*
 * mod-retail-collection loader.
 *
 * The module is mostly data: world database rows (data/sql/db-world) for the mounts' and pets' spells, items and creatures, which the client knows from the spell patch. The Tofu Worldview fork adds one spell script, for the scaling mounts (src/RetailMountsScaling.cpp).
 *
 * AzerothCore looks up a loader symbol derived from the module's folder name: for folder "mod-retail-collection" that symbol is exactly "Addmod_retail_collectionScripts". If you clone the repo under a different folder name, rename this function to match.
 *
 * Released under the MIT License.
 */

void AddRetailMountsScripts();

void Addmod_retail_collectionScripts()
{
    AddRetailMountsScripts();
}
