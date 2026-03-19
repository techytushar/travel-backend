const admin = require('firebase-admin');
const serviceAccount = require('./serviceAccountKey.json');

admin.initializeApp({
  credential: admin.credential.cert(serviceAccount)
});

const db = admin.firestore();

async function migrate() {
  const usersSnapshot = await db.collection('users').get();

  let totalMigrated = 0;

  for (const userDoc of usersSnapshot.docs) {
    const userId = userDoc.id;

    const itinerariesSnapshot = await db
      .collection('users')
      .doc(userId)
      .collection('itineraries')
      .get();

    for (const doc of itinerariesSnapshot.docs) {
      const data = doc.data();

      await db.collection('itineraries').doc(doc.id).set({
        ...data,
        ownerId: userId,
        visibility: data.visibility || 'private',
        shareToken: data.shareToken || Math.random().toString(36).substring(2, 10)
      });

      await doc.ref.delete();
      totalMigrated++;
      console.log('Migrated:', doc.id);
    }
  }

  console.log('Done. Total migrated:', totalMigrated);
}

migrate();